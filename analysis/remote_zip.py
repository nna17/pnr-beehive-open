"""Read members of a large remote ZIP with HTTP range requests, without downloading the whole archive.

Usage:
    python remote_zip.py list  <url>                      -> names and sizes of all members
    python remote_zip.py fetch <url> <pattern> <out_dir>  -> extract only members whose name contains <pattern>
"""
import io
import os
import sys
import urllib.request
import zipfile


class HTTPRangeFile(io.RawIOBase):
    """Seekable, read-only file object backed by HTTP range requests."""

    def __init__(self, url):
        self.url = url
        req = urllib.request.Request(url, method="HEAD")
        with urllib.request.urlopen(req, timeout=60) as r:
            self.url = r.geturl()                       # follow redirects once
            self.size = int(r.headers["Content-Length"])
        self.pos = 0

    def seekable(self):
        return True

    def readable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        self.pos = {0: offset, 1: self.pos + offset, 2: self.size + offset}[whence]
        return self.pos

    def read(self, n=-1):
        if n is None or n < 0:
            n = self.size - self.pos
        if n == 0 or self.pos >= self.size:
            return b""
        end = min(self.pos + n, self.size) - 1
        req = urllib.request.Request(self.url, headers={"Range": f"bytes={self.pos}-{end}"})
        with urllib.request.urlopen(req, timeout=300) as r:
            data = r.read()
        self.pos += len(data)
        return data

    def readinto(self, b):
        data = self.read(len(b))
        b[:len(data)] = data
        return len(data)


def main():
    mode, url = sys.argv[1], sys.argv[2]
    zf = zipfile.ZipFile(io.BufferedReader(HTTPRangeFile(url), buffer_size=1 << 20))
    if mode == "list":
        for i in zf.infolist():
            print(f"{i.file_size:>12} {i.compress_size:>12} {i.filename}")
        return
    pattern, out_dir = sys.argv[3], sys.argv[4]
    os.makedirs(out_dir, exist_ok=True)
    for i in zf.infolist():
        if pattern in i.filename and not i.is_dir():
            target = os.path.join(out_dir, os.path.basename(i.filename))
            with zf.open(i) as src, open(target, "wb") as dst:
                while chunk := src.read(1 << 20):
                    dst.write(chunk)
            print("extracted", i.filename, i.file_size)


if __name__ == "__main__":
    main()
