# #
# # Copyright (C) 2025 pdnguyen of HCMC University of Technology VNU-HCM.
# # All rights reserved.
# # This file is part of the CO3093/CO3094 course.
# #
# # WeApRous release
# #
# # The authors hereby grant to Licensee personal permission to use
# # and modify the Licensed Source Code for the sole purpose of studying
# # while attending the course
# #

# """
# daemon.response
# ~~~~~~~~~~~~~~~~~

# This module provides a :class: `Response <Response>` object to manage and persist 
# response settings (cookies, auth, proxies), and to construct HTTP responses
# based on incoming requests. 

# The current version supports MIME type detection, content loading and header formatting
# """
import datetime
import os
import mimetypes
from .dictionary import CaseInsensitiveDict

BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

class Response():   
    """The :class:`Response <Response>` object...
    ... (giữ nguyên docstring) ...
    """

    __attrs__ = [
        "_content",
        "_header",
        "status_code",
        "method",
        "headers",
        "url",
        "history",
        "encoding",
        "reason",
        "cookies",
        "elapsed",
        "request",
        "body",
        "reason",
    ]


    def __init__(self, request=None):
        """
        Initializes a new :class:`Response <Response>` object.
        """

        self._content = b"" 
        self._content_consumed = False
        self._next = None
        self.status_code = 200 
        self.headers = {}
        self.headers['Content-Type'] = 'text/html' 
        self.url = None
        self.encoding = None
        self.history = []
        self.reason = None
        self.cookies = CaseInsensitiveDict()
        self.new_cookie = None
        self.elapsed = datetime.timedelta(0)
        self.request = None


    def get_mime_type(self, path):
        """
        Determines the MIME type of a file based on its path.
        """
        if path.endswith('.ico'):
            return 'image/x-icon'

        try:
            mime_type, _ = mimetypes.guess_type(path)
        except Exception:
            return 'application/octet-stream'
        return mime_type or 'application/octet-stream'


    def prepare_content_type(self, mime_type='text/html'):
        """
        Prepares the Content-Type header and determines the base directory
        ... (docstring) ...
        """
        
        # --- SỬA LỖI ĐƯỜNG DẪN STATIC ---
        # Luôn đặt base_dir là thư mục gốc của dự án
        base_dir = BASE_DIR 

        try:
            main_type, sub_type = mime_type.split('/', 1)
        except ValueError:
            if mime_type == 'image/x-icon' or mime_type == 'image/vnd.microsoft.icon':
                main_type, sub_type = 'image', 'x-icon'
            else:
                raise ValueError("Invalid MIME type: {}".format(mime_type))

        print("[Response] processing MIME main_type={} sub_type={}".format(main_type,sub_type))
        
        # Chỉ cần set Content-Type header
        if main_type == 'text':
            self.headers['Content-Type']='text/{}'.format(sub_type)
        elif main_type == 'image':
            self.headers['Content-Type']='image/{}'.format(sub_type)
        elif main_type == 'application':
            self.headers['Content-Type']='application/{}'.format(sub_type)
        else:
            raise ValueError("Invalid MEME type: main_type={} sub_type={}".format(main_type,sub_type))

        return base_dir
        # --- KẾT THÚC SỬA LỖI ---


    def build_content(self, path, base_dir):
        """
        Loads the objects file from storage space.
        ... (docstring) ...
        """
    
        # --- SỬA LỖI ĐƯỜNG DẪN STATIC ---
        
        clean_path = path.lstrip('/').lstrip('\\')
        
        # Xác định thư mục con (www, static, hay apps)
        # dựa trên đường dẫn (path)
        
        target_dir = ""
        # Nếu đường dẫn BẮT ĐẦU bằng 'static/'
        if clean_path.startswith('static/'):
            target_dir = os.path.join(base_dir, "static")
            # Loại bỏ 'static/' khỏi clean_path
            clean_path = clean_path[len('static/'):]

        elif clean_path.startswith('css/') or \
            clean_path.startswith('images/') or \
            clean_path.startswith('js/'):
            # Tự động trỏ vào thư mục static
            target_dir = os.path.join(base_dir, "static")
                    
        # Nếu đường dẫn BẮT ĐẦU bằng 'apps/'
        elif clean_path.startswith('apps/'):
             target_dir = os.path.join(base_dir, "apps")
             clean_path = clean_path[len('apps/'):]
        
        # Mặc định là 'www' cho các tệp như index.html, chat.html
        else:
             target_dir = os.path.join(base_dir, "www")
        
        filepath = os.path.join(target_dir, clean_path)
        # --- KẾT THÚC SỬA LỖI ---

        # Chống path traversal
        if not os.path.abspath(filepath).startswith(os.path.abspath(target_dir)):
            print("[Response] Path traversal attempt blocked: {}".format(path))
            return 0, b""

        print("[Response] serving the object at location {}".format(filepath))

        try:
            with open(filepath, 'rb') as f:
                content = f.read()
            return len(content), content
        except FileNotFoundError:
            print("[Response] File not found: {}".format(filepath))
            return 0, b""
        except Exception as e:
            print("[Response] Error reading file {}: {}".format(filepath, e))
            return 0, b""


    def build_response_header(self, request):
        """
        Constructs the HTTP response headers...
        """
        
        # (Hàm này đã đúng, giữ nguyên)
        
        status_reasons = { 200: "OK", 401: "Unauthorized", 404: "Not Found" }
        reason = status_reasons.get(self.status_code, "OK")
        
        header_lines = []
        header_lines.append("HTTP/1.1 {} {}".format(self.status_code, reason))

        rsphdr = self.headers
        
        content_len = len(self._content) if self._content else 0
        rsphdr["Content-Length"] = content_len
        rsphdr["Date"] = datetime.datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT")
        rsphdr["Connection"] = "close"
        rsphdr["Cache-Control"] = "no-cache" 
        rsphdr["Pragma"] = "no-cache"

        if self.new_cookie:
            rsphdr['Set-Cookie'] = self.new_cookie

        for key, value in rsphdr.items():
            header_lines.append("{}: {}".format(key, value))

        fmt_header = "\r\n".join(header_lines) + "\r\n\r\n"
        
        return fmt_header.encode('utf-8')


    def build_notfound(self):
        """
        Constructs a standard 404 Not Found HTTP response.
        """
        
        # (Hàm này đã đúng, giữ nguyên)
        
        self.status_code = 404
        self.headers['Content-Type'] = 'text/html'
        self._content = b"<html><body><h1>404 Not Found</h1></body></html>"
        self._header = self.build_response_header(None)
        
        return self._header + self._content


    def build_response(self, request):
        """
        Builds a full HTTP response...
        """

        # (Hàm này đã đúng, giữ nguyên)

        path = request.path

        if path == '/':
            path = '/index.html'

        mime_type = self.get_mime_type(path)
        print("[Response] {} path {} mime_type {}".format(request.method, request.path, mime_type))

        base_dir = ""

        try:
            base_dir = self.prepare_content_type(mime_type)
        except ValueError:
            print("[Response] Unsupported MIME type: {}".format(mime_type))
            return self.build_notfound()
        
        c_len, self._content = self.build_content(path, base_dir)

        if c_len == 0:
             if path == '/index.html':
                 pass 
             else:
                 return self.build_notfound()
        
        self._header = self.build_response_header(request)

        return self._header + self._content