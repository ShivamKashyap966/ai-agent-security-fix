"""Keeps outside links and images out of the assistant's replies.

A link can send a visitor to a fake page. An image loads by itself, so its
address can carry data to a stranger's server without a click. A reply may
keep a link only when its real destination is ibm.com or a subdomain of it.
Every image is removed, wherever it is hosted.
"""

import html
import re
import unicodedata
from urllib.parse import urlparse

# Characters that end a plain web address in running text.
_STOP = r"\s<>()\[\]\"'`"

# A markdown image: ![alt](address) or ![alt][reference].
_MARKDOWN_IMAGE = re.compile(r"!\[[^\]]*\](?:\([^)]*\)|\[[^\]]*\])")
# A markdown link: [text](address "title").
_MARKDOWN_LINK = re.compile(r"\[([^\]]*)\]\(\s*<?([^)\s>]*)>?[^)]*\)")
# An HTML tag that opens a link.
_HTML_LINK = re.compile(r"<a\b[^>]*>", re.IGNORECASE)
_HREF = re.compile(r"""\bhref\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s>]+))""", re.IGNORECASE)
# Any other HTML tag that loads or points to something, and every <img>.
_HTML_LOADER = re.compile(
    r"<img\b[^>]*>|<(?!a\b|/)[^>]*\b(?:src|srcset|href|action|data|poster|background)\s*=[^>]*>",
    re.IGNORECASE,
)
# A web address in plain text: with a scheme, with // in front, starting with
# www., a scheme with no slashes (javascript:, data:, mailto:), or a host
# name followed by a path. Backslashes count as slashes, as browsers do.
_ADDRESS = re.compile(
    rf"(?:\b[a-z][a-z0-9+.\-]*:)?[/\\]{{2}}[^{_STOP}]+"
    rf"|\bwww\.[^{_STOP}]+"
    rf"|\b(?:javascript|data|vbscript|mailto|ftp|file):[^{_STOP}]+"
    rf"|\b(?:[a-z0-9\-]+\.)+[a-z]{{2,}}[/\\][^{_STOP}]*",
    re.IGNORECASE,
)
_SCHEME = re.compile(r"([a-z][a-z0-9+.\-]*):", re.IGNORECASE)


def _tidy(text):
    """Remove invisible characters and decode look-alike forms before scanning."""
    text = html.unescape(unicodedata.normalize("NFKC", text))
    return "".join(
        ch for ch in text if ch in "\n\r\t" or unicodedata.category(ch) not in ("Cc", "Cf")
    )


def is_ibm_address(address):
    """True if this address really leads to ibm.com or a subdomain of it."""
    address = address.strip().replace("\\", "/").rstrip(".,;:!?")
    scheme = _SCHEME.match(address)
    if scheme and not address[scheme.end():].startswith("//"):
        return False  # javascript:, data:, mailto: and the like
    if scheme and scheme.group(1).lower() not in ("http", "https"):
        return False
    if not scheme and not address.startswith("//"):
        address = "//" + address  # www.example.com/x or example.com/x
    try:
        host = (urlparse(address).hostname or "").lower()
    except ValueError:
        return False
    return host == "ibm.com" or host.endswith(".ibm.com")


def _keep_markdown_link(match):
    return match.group(0) if is_ibm_address(match.group(2)) else match.group(1)


def _keep_html_link(match):
    href = _HREF.search(match.group(0))
    address = next((group for group in href.groups() if group), "") if href else ""
    return match.group(0) if is_ibm_address(address) else ""


def _keep_address(match):
    return match.group(0) if is_ibm_address(match.group(0)) else ""


def remove_outside_links(text):
    """Return the text with every image and every non-IBM link taken out."""
    text = _tidy(text)
    text = _MARKDOWN_IMAGE.sub("", text)
    text = _HTML_LOADER.sub("", text)
    text = _MARKDOWN_LINK.sub(_keep_markdown_link, text)
    text = _HTML_LINK.sub(_keep_html_link, text)
    return _ADDRESS.sub(_keep_address, text)
