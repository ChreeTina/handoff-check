"""Exercise the public command with synthetic ZIPs in temporary directories."""
import hashlib, json, subprocess, sys, tempfile, unittest
from pathlib import Path
from zipfile import ZipFile

CLI = Path(__file__).resolve().parent / "resume-check/scripts/check.py"
GOOD = b"synthetic fixture"
HASH = hashlib.sha256(GOOD).hexdigest()


class ArchiveCases(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name)/"pack.zip"
        self.policy = Path(temp.name)/"policy.json"
        self.policy.write_text('{"version":1,"required":{"browser-export":"live"}}')

    def pack(self, payload=GOOD, extras=(), manifest=None):
        with ZipFile(self.path,"w") as z:
            if payload is not None:
                z.writestr("pack/a.txt", payload)
            for name, data in extras:
                z.writestr(name,data)
            z.writestr("pack/SHA256SUMS.txt",
                       manifest if manifest is not None else f"{HASH}  a.txt\n")

    def invoke(self, code, *args):
        p = subprocess.run([sys.executable,str(CLI),"--archive",str(self.path),*map(str,args)],
                           capture_output=True,text=True)
        self.assertEqual(p.returncode,code,p.stdout+p.stderr)
        return json.loads(p.stdout)

    def test_legacy_with_without_policy(self):
        self.pack()
        self.assertEqual(self.invoke(0)["evidence"]["status"],"not_assessed")
        r = self.invoke(1,"--policy",self.policy)
        self.assertEqual(r["integrity"]["matched"],1)
        self.assertEqual(r["evidence"]["status"],"hold")

    def test_modified(self):
        self.pack(b"changed")
        self.assertEqual(self.invoke(1)["integrity"]["modified"],["pack/a.txt"])

    def test_missing_and_unlisted(self):
        self.pack(None,[("pack/extra.txt",b"extra")])
        r=self.invoke(1)["integrity"]
        self.assertEqual((r["missing"],r["unlisted"]),(["pack/a.txt"],["pack/extra.txt"]))

    def test_archive_digest(self):
        self.pack()
        self.invoke(1,"--expected-archive-sha256","0"*64)
        h=hashlib.sha256(self.path.read_bytes()).hexdigest()
        self.assertTrue(self.invoke(0,"--expected-archive-sha256",h)
                        ["integrity"]["expected_digest_checked"])

    def test_reject_unsafe_or_ambiguous_members(self):
        for name in ("pack/../outside", "PACK/A.TXT", "SHA256SUMS.txt"):
            with self.subTest(member=name):
                self.pack(extras=[(name,b"x")])
                self.invoke(2)

    def test_reject_unsafe_manifest_path(self):
        self.pack(manifest=f"{HASH}  ../a.txt\n")
        self.invoke(2)

    def test_reject_invalid_zip(self):
        self.path.write_bytes(b"not a zip")
        self.invoke(2)

    def test_receipts_are_declarations_only(self):
        for kind, code, status in (("fixture",1,"hold"),("live",0,"declared_evidence_matched")):
            with self.subTest(kind=kind):
                receipt=json.dumps({"version":1,"pending_jobs":[],"checks":{
                    "browser-export":{"kind":kind,"result":"pass","file":"a.txt","sha256":HASH}}}).encode()
                h=hashlib.sha256(receipt).hexdigest()
                self.pack(extras=[("pack/receipts.json",receipt)],
                          manifest=f"{HASH}  a.txt\n{h}  receipts.json\n")
                evidence=self.invoke(code,"--policy",self.policy)["evidence"]
                self.assertEqual(evidence["status"],status)
                self.assertFalse(evidence["release_approved"])
                self.assertFalse(evidence["checkout_verified"])
