#!/usr/bin/env python3
"""Inline the official ethers 6.13.4 UMD bundle into a signing page so it needs NO CDN fetch (MetaMask mobile webview).
usage: python3 inline_ethers.py <page.html> [...]   (idempotent; edits in place)
The bundle (notes/vendor/ethers-6.13.4.umd.min.js) is package/dist/ethers.umd.min.js from the npm tarball ethers@6.13.4,
tarball integrity sha512-21YtnZVg4/zKkCQPjrDj38B1r4nQvTZLopUGMLQ1ePU2zV/joCfDC3t3iKQjWRzjjjbzR+mdAIoikeBRNkdllA==
The page's existing loadEthers() returns immediately when window.ethers is already set, so the CDN path is only a dead fallback."""
import hashlib, os, sys
here = os.path.dirname(os.path.abspath(__file__))
BUNDLE = os.path.join(here, 'ethers-6.13.4.umd.min.js')
BUNDLE_SHA256 = open(os.path.join(here, 'ethers-6.13.4.umd.min.js.sha256')).read().split()[0]
OPEN, CLOSE = '<script>', '<' + '/script>'
MARK = '<!-- ethers 6.13.4 UMD (inline, no CDN) sha256 '
def bundle():
    b = open(BUNDLE, 'rb').read()
    assert hashlib.sha256(b).hexdigest() == BUNDLE_SHA256, 'vendored ethers bundle hash mismatch'
    s = b.decode()
    assert CLOSE not in s.lower() and '<!--' not in s and '<script' not in s.lower()
    return s
def inline(html):
    if MARK in html: return html
    i = html.index(OPEN)  # first inline <script> = the page logic; the bundle goes right before it
    block = MARK + BUNDLE_SHA256 + ' -->\n' + OPEN + bundle() + '\n' + CLOSE + '\n'
    return html[:i] + block + html[i:]
if __name__ == '__main__':
    for p in sys.argv[1:]:
        h = open(p).read(); o = inline(h); open(p, 'w').write(o)
        print(p, 'already inline' if o == h else 'inlined', len(o.encode()), 'bytes')
