"""Read-only MCP resources backed by the published mcp_resources directory."""

import base64
import mimetypes
import os
import re
import sys
from pathlib import Path
from urllib.parse import quote, unquote, urlsplit


class McpResources:
    URI_PREFIX = "petp://resources/"

    def __init__(self, root=None):
        if root is None:
            # PyInstaller keeps bundled data under _MEIPASS on every platform.
            root = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent.parent)) / "mcp_resources"
        self._source_root = Path(root)
        self.root = self._source_root.resolve()

    def validate_publication(self):
        # Build tools may dereference links, defeating the runtime directory boundary.
        if self._source_root.is_symlink():
            raise ValueError(f"Symbolic links are not supported in mcp_resources: {self._source_root}")
        for path in self.root.rglob("*"):
            if path.is_symlink():
                raise ValueError(f"Symbolic links are not supported in mcp_resources: {path}")

    @staticmethod
    def _mime_type(path):
        mime_type, encoding = mimetypes.guess_type(path.name)
        return mime_type if mime_type and not encoding else "application/octet-stream"

    def list_resources(self):
        resources = []
        for path in sorted(self.root.rglob("*")):
            if not path.is_file() or not path.resolve().is_relative_to(self.root):
                continue
            name = path.relative_to(self.root).as_posix()
            resources.append({
                "uri": self.URI_PREFIX + quote(name, safe="/"),
                "name": name,
                "mimeType": self._mime_type(path),
                "size": path.stat().st_size,
            })
        return resources

    def read_resource(self, uri):
        if not isinstance(uri, str) or not uri or re.search(r"[\x00-\x20\x7f]", uri):
            raise ValueError("Invalid resource URI")
        parsed = urlsplit(uri)
        if (parsed.scheme != "petp" or parsed.netloc != "resources"
                or "?" in uri or "#" in uri
                or not parsed.path.startswith("/")
                or re.search(r"%(?![0-9a-fA-F]{2})", parsed.path)):
            raise ValueError("Invalid resource URI")
        relative = unquote(parsed.path[1:], errors="strict")
        if (any(part in ("", ".", "..") for part in relative.split("/"))
                or "\x00" in relative
                or (os.name == "nt" and ("\\" in relative or ":" in relative))):
            raise ValueError("Invalid resource path")
        path = (self.root / relative).resolve()
        if not path.is_relative_to(self.root) or not path.is_file():
            raise FileNotFoundError(uri)

        mime_type = self._mime_type(Path(relative))
        data = path.read_bytes()
        content = {"uri": uri, "mimeType": mime_type}
        if (mime_type.startswith("text/") or mime_type.endswith(("+json", "+xml"))
                or mime_type in ("application/json", "application/xml",
                                 "application/javascript", "application/yaml",
                                 "application/x-yaml", "application/toml")):
            try:
                text = data.decode("utf-8")
                if "\x00" not in text:
                    content["text"] = text
                    return content
            except UnicodeDecodeError:
                pass
        content["blob"] = base64.b64encode(data).decode("ascii")
        return content
