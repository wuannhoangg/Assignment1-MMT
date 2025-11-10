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
# import datetime
# import os
# import mimetypes
# from .dictionary import CaseInsensitiveDict

# BASE_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# class Response():
#     """The :class:`Response <Response>` object, which contains a
#     server's response to an HTTP request.

#     Instances are generated from a :class:`Request <Request>` object, and
#     should not be instantiated manually; doing so may produce undesirable
#     effects.

#     :class:`Response <Response>` object encapsulates headers, content, 
#     status code, cookies, and metadata related to the request-response cycle.
#     It is used to construct and serve HTTP responses in a custom web server.

#     :attrs status_code (int): HTTP status code (e.g., 200, 404).
#     :attrs headers (dict): dictionary of response headers.
#     :attrs url (str): url of the response.
#     :attrsencoding (str): encoding used for decoding response content.
#     :attrs history (list): list of previous Response objects (for redirects).
#     :attrs reason (str): textual reason for the status code (e.g., "OK", "Not Found").
#     :attrs cookies (CaseInsensitiveDict): response cookies.
#     :attrs elapsed (datetime.timedelta): time taken to complete the request.
#     :attrs request (PreparedRequest): the original request object.

#     Usage::

#       >>> import Response
#       >>> resp = Response()
#       >>> resp.build_response(req)
#       >>> resp
#       <Response>
#     """

#     __attrs__ = [
#         "_content",
#         "_header",
#         "status_code",
#         "method",
#         "headers",
#         "url",
#         "history",
#         "encoding",
#         "reason",
#         "cookies",
#         "elapsed",
#         "request",
#         "body",
#         "reason",
#     ]


#     def __init__(self, request=None):
#         """
#         Initializes a new :class:`Response <Response>` object.

#         : params request : The originating request object.
#         """

#         # self._content = False
#         self.content = b""
#         self._content_consumed = False
#         self._next = None

#         #: Integer Code of responded HTTP Status, e.g. 404 or 200.
#         # self.status_code = None
#         self.status_code = 200

#         #: Case-insensitive Dictionary of Response Headers.
#         #: For example, ``headers['content-type']`` will return the
#         #: value of a ``'Content-Type'`` response header.
#         self.headers = {}

#         self.headers['Content-Type'] = 'text/html'

#         #: URL location of Response.
#         self.url = None

#         #: Encoding to decode with when accessing response text.
#         self.encoding = None

#         #: A list of :class:`Response <Response>` objects from
#         #: the history of the Request.
#         self.history = []

#         #: Textual reason of responded HTTP Status, e.g. "Not Found" or "OK".
#         self.reason = None

#         #: A of Cookies the response headers.
#         self.cookies = CaseInsensitiveDict()

#         self.new_cookie = None

#         #: The amount of time elapsed between sending the request
#         self.elapsed = datetime.timedelta(0)

#         #: The :class:`PreparedRequest <PreparedRequest>` object to which this
#         #: is a response.
#         self.request = None


#     def get_mime_type(self, path):
#         """
#         Determines the MIME type of a file based on its path.

#         "params path (str): Path to the file.

#         :rtype str: MIME type string (e.g., 'text/html', 'image/png').
#         """

#         if path.endswith('.ico'):
#             return 'image/x-icon'

#         try:
#             mime_type, _ = mimetypes.guess_type(path)
#         except Exception:
#             return 'application/octet-stream'
#         return mime_type or 'application/octet-stream'


#     # def prepare_content_type(self, mime_type='text/html'):
#     #     """
#     #     Prepares the Content-Type header and determines the base directory
#     #     for serving the file based on its MIME type.

#     #     :params mime_type (str): MIME type of the requested resource.

#     #     :rtype str: Base directory path for locating the resource.

#     #     :raises ValueError: If the MIME type is unsupported.
#     #     """
        
#     #     # base_dir = ""
#     #     base_dir = BASE_DIR

#     #     # Processing mime_type based on main_type and sub_type
#     #     # main_type, sub_type = mime_type.split('/', 1)
#     #     # try:
#     #     #     main_type, sub_type = mime_type.split('/', 1)
#     #     # except ValueError:
#     #     #     if mime_type == 'image/x-icon':
#     #     #         main_type, sub_type = 'image', 'x-icon'
#     #     #     else:
#     #     #         raise ValueError("Invalid MIME type: {}".format(mime_type))


#     #     # print("[Response] processing MIME main_type={} sub_type={}".format(main_type,sub_type))

#     #     try:
#     #         main_type, sub_type = mime_type.split('/', 1)
#     #     except ValueError:
#     #         if mime_type == 'image/x-icon' or mime_type == 'image/vnd.microsoft.icon':
#     #             main_type, sub_type = 'image', 'x-icon'
#     #         else:
#     #             raise ValueError("Invalid MIME type: {}".format(mime_type))

#     #     print("[Response] processing MIME main_type={} sub_type={}".format(main_type,sub_type))
#     #     # if main_type == 'text':
#     #     #     self.headers['Content-Type']='text/{}'.format(sub_type)
#     #     #     if sub_type == 'plain' or sub_type == 'css':
#     #     #         base_dir = BASE_DIR+"static/"
#     #     #     elif sub_type == 'html':
#     #     #         base_dir = BASE_DIR+"www/"
#     #     #     else:
#     #     #         handle_text_other(sub_type)
#     #     # elif main_type == 'image':
#     #     #     base_dir = BASE_DIR+"static/"
#     #     #     self.headers['Content-Type']='image/{}'.format(sub_type)
#     #     # elif main_type == 'application':
#     #     #     base_dir = BASE_DIR+"apps/"
#     #     #     self.headers['Content-Type']='application/{}'.format(sub_type)
#     #     #
#     #     #  TODO: process other mime_type
#     #     #        application/xml       
#     #     #        application/zip
#     #     #        ...
#     #     #        text/csv
#     #     #        text/xml
#     #     #        ...
#     #     #        video/mp4 
#     #     #        video/mpeg
#     #     #        ...
#     #     #
#     #     if main_type == 'text':
#     #         self.headers['Content-Type']='text/{}'.format(sub_type)
#     #     elif main_type == 'image':
#     #         self.headers['Content-Type']='image/{}'.format(sub_type)
#     #     elif main_type == 'application':
#     #         self.headers['Content-Type']='application/{}'.format(sub_type)
#     #     else:
#     #         raise ValueError("Invalid MEME type: main_type={} sub_type={}".format(main_type,sub_type))

#     #     return base_dir


#     def prepare_content_type(self, mime_type='text/html'):
#         """
#         Prepares the Content-Type header and determines the base directory
#         ... (docstring) ...
#         """
        
#         # --- SỬA LỖI ĐƯỜNG DẪN STATIC ---
#         # Luôn đặt base_dir là thư mục gốc của dự án
#         base_dir = BASE_DIR 

#         try:
#             main_type, sub_type = mime_type.split('/', 1)
#         except ValueError:
#             if mime_type == 'image/x-icon' or mime_type == 'image/vnd.microsoft.icon':
#                 main_type, sub_type = 'image', 'x-icon'
#             else:
#                 raise ValueError("Invalid MIME type: {}".format(mime_type))

#         print("[Response] processing MIME main_type={} sub_type={}".format(main_type,sub_type))
        
#         # Chỉ cần set Content-Type header
#         if main_type == 'text':
#             self.headers['Content-Type']='text/{}'.format(sub_type)
#         elif main_type == 'image':
#             self.headers['Content-Type']='image/{}'.format(sub_type)
#         elif main_type == 'application':
#             self.headers['Content-Type']='application/{}'.format(sub_type)
#         else:
#             raise ValueError("Invalid MEME type: main_type={} sub_type={}".format(main_type,sub_type))

#         return base_dir


#     # def build_content(self, path, base_dir):
#     #     """
#     #     Loads the objects file from storage space.

#     #     :params path (str): relative path to the file.
#     #     :params base_dir (str): base directory where the file is located.

#     #     :rtype tuple: (int, bytes) representing content length and content data.
#     #     """
    
#     #     # filepath = os.path.join(base_dir, path.lstrip('/'))
#     #     clean_path = path.lstrip('/').lstrip('\\')
        
#     #     # Xác định thư mục con (www, static, hay apps)
#     #     # dựa trên đường dẫn (path) thay vì MIME type
        
#     #     target_dir = ""
#     #     if clean_path.startswith('static/'):
#     #         target_dir = os.path.join(base_dir, "static")
#     #         # Loại bỏ 'static/' khỏi clean_path vì base_dir đã bao gồm nó
#     #         clean_path = clean_path[len('static/'):]
#     #     elif clean_path.startswith('apps/'):
#     #          target_dir = os.path.join(base_dir, "apps")
#     #          clean_path = clean_path[len('apps/'):]
#     #     else:
#     #          # Mặc định là 'www' cho các tệp như index.html, chat.html
#     #          target_dir = os.path.join(base_dir, "www")
        
#     #     filepath = os.path.join(target_dir, clean_path)

#     #     if not os.path.abspath(filepath).startswith(os.path.abspath(base_dir)):
#     #         print("[Response] Path traversal attempt blocked: {}".format(path))
#     #         return 0, b""

#     #     print("[Response] serving the object at location {}".format(filepath))
#     #         #
#     #         #  TODO: implement the step of fetch the object file
#     #         #        store in the return value of content
#     #         #
#     #     try:
#     #         with open(filepath, 'rb') as f:
#     #             content = f.read()
#     #         return len(content), content
#     #     except FileNotFoundError:
#     #         print("[Response] File not found: {}".format(filepath))
#     #         # Trả về 0 và nội dung rỗng nếu không tìm thấy file
#     #         return 0, b""
#     #     except Exception as e:
#     #         print("[Response] Error reading file {}: {}".format(filepath, e))
#     #         return 0, b""
        
#     #     # return len(content), content



#     def build_content(self, path, base_dir):
#         """
#         Loads the objects file from storage space.
#         ... (docstring) ...
#         """
    
#         # --- SỬA LỖI ĐƯỜNG DẪN STATIC ---
        
#         clean_path = path.lstrip('/').lstrip('\\')
        
#         # Xác định thư mục con (www, static, hay apps)
#         # dựa trên đường dẫn (path)
        
#         target_dir = ""
#         # Nếu đường dẫn BẮT ĐẦU bằng 'static/'
#         if clean_path.startswith('static/'):
#             target_dir = os.path.join(base_dir, "static")
#             # Loại bỏ 'static/' khỏi clean_path
#             clean_path = clean_path[len('static/'):]
        
#         # Nếu đường dẫn BẮT ĐẦU bằng 'apps/'
#         elif clean_path.startswith('apps/'):
#              target_dir = os.path.join(base_dir, "apps")
#              clean_path = clean_path[len('apps/'):]
        
#         # Mặc định là 'www' cho các tệp như index.html, chat.html
#         else:
#              target_dir = os.path.join(base_dir, "www")
        
#         filepath = os.path.join(target_dir, clean_path)
#         # --- KẾT THÚC SỬA LỖI ---

#         # Chống path traversal
#         if not os.path.abspath(filepath).startswith(os.path.abspath(target_dir)):
#             print("[Response] Path traversal attempt blocked: {}".format(path))
#             return 0, b""

#         print("[Response] serving the object at location {}".format(filepath))

#         try:
#             with open(filepath, 'rb') as f:
#                 content = f.read()
#             return len(content), content
#         except FileNotFoundError:
#             print("[Response] File not found: {}".format(filepath))
#             return 0, b""
#         except Exception as e:
#             print("[Response] Error reading file {}: {}".format(filepath, e))
#             return 0, b""


#     def build_response_header(self, request):
#         """
#         Constructs the HTTP response headers based on the class:`Request <Request>
#         and internal attributes.

#         :params request (class:`Request <Request>`): incoming request object.

#         :rtypes bytes: encoded HTTP response header.
#         """
#         reqhdr = request.headers
#         rsphdr = self.headers

#         #Build dynamic headers
#         headers = {
#                 "Accept": "{}".format(reqhdr.get("Accept", "application/json")),
#                 "Accept-Language": "{}".format(reqhdr.get("Accept-Language", "en-US,en;q=0.9")),
#                 "Authorization": "{}".format(reqhdr.get("Authorization", "Basic <credentials>")),
#                 "Cache-Control": "no-cache",
#                 "Content-Type": "{}".format(self.headers['Content-Type']),
#                 "Content-Length": "{}".format(len(self._content)),
# #                "Cookie": "{}".format(reqhdr.get("Cookie", "sessionid=xyz789")), #dummy cooki
#         #
#         # TODO prepare the request authentication
#         #
        
# 	# self.auth = ...
#                 "Date": "{}".format(datetime.datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT")),
#                 "Max-Forward": "10",
#                 "Pragma": "no-cache",
#                 "Proxy-Authorization": "Basic dXNlcjpwYXNz",  # example base64
#                 "Warning": "199 Miscellaneous warning",
#                 "User-Agent": "{}".format(reqhdr.get("User-Agent", "Chrome/123.0.0.0")),
#             }
        
#         if self.new_cookie:
#             headers["Set-Cookie"] = self.new_cookie

#         # Header text alignment
#             #
#             #  TODO: implement the header building to create formated
#             #        header from the provied headers
#             #
#         status_reasons = {
#             200: "OK",
#             401: "Unauthorized",
#             404: "Not Found"
#         }
#         reason = status_reasons.get(self.status_code, "OK")

#         status_line = "HTTP/1.1 {} {}\r\n".format(self.status_code, reason)

#         header_lines = []
#         header_lines.append("HTTP/1.1 {} {}".format(self.status_code, reason))

#         rsphdr = self.headers
        
#         # Sửa lỗi: _content có thể chưa được set
#         content_len = len(self._content) if self._content else 0
#         rsphdr["Content-Length"] = content_len
#         rsphdr["Date"] = datetime.datetime.utcnow().strftime("%a, %d %b %Y %H:%M:%S GMT")
#         rsphdr["Connection"] = "close"
#         rsphdr["Cache-Control"] = "no-cache" 
#         rsphdr["Pragma"] = "no-cache"

#         if self.new_cookie:
#             rsphdr['Set-Cookie'] = self.new_cookie

#         for key, value in rsphdr.items():
#             header_lines.append("{}: {}".format(key, value))

#         fmt_header = "\r\n".join(header_lines) + "\r\n\r\n"
        
#         return fmt_header.encode('utf-8')


#     def build_notfound(self):
#         """
#         Constructs a standard 404 Not Found HTTP response.

#         :rtype bytes: Encoded 404 response.
#         """

#         return (
#                 "HTTP/1.1 404 Not Found\r\n"
#                 "Accept-Ranges: bytes\r\n"
#                 "Content-Type: text/html\r\n"
#                 "Content-Length: 13\r\n"
#                 "Cache-Control: max-age=86000\r\n"
#                 "Connection: close\r\n"
#                 "\r\n"
#                 "404 Not Found"
#             ).encode('utf-8')


#     def build_response(self, request):
#         """
#         Builds a full HTTP response including headers and content based on the request.

#         :params request (class:`Request <Request>`): incoming request object.

#         :rtype bytes: complete HTTP response using prepared headers and content.
#         """

#         # path = request.path

#         # mime_type = self.get_mime_type(path)
#         # print("[Response] {} path {} mime_type {}".format(request.method, request.path, mime_type))

#         # base_dir = ""

#         # #If HTML, parse and serve embedded objects
#         # if path.endswith('.html') or mime_type == 'text/html':
#         #     base_dir = self.prepare_content_type(mime_type = 'text/html')
#         # elif mime_type == 'text/css':
#         #     base_dir = self.prepare_content_type(mime_type = 'text/css')
#         # #
#         # # TODO: add support objects
#         # #

#         # if path.endswith('.html') or mime_type == 'text/html':
#         #     base_dir = self.prepare_content_type(mime_type = 'text/html')
        
#         # elif mime_type == 'text/css':
#         #     base_dir = self.prepare_content_type(mime_type = 'text/css')
        
#         # # Thêm hỗ trợ cho các loại ảnh
#         # elif mime_type == 'image/png':
#         #     base_dir = self.prepare_content_type(mime_type = 'image/png')
#         # elif mime_type == 'image/jpeg':
#         #     base_dir = self.prepare_content_type(mime_type = 'image/jpeg')
#         # elif mime_type == 'image/x-icon' or mime_type == 'image/vnd.microsoft.icon':
#         #     base_dir = self.prepare_content_type(mime_type = mime_type)
        
#         # elif mime_type == 'application/javascript':
#         #     base_dir = self.prepare_content_type(mime_type = 'application/javascript')

            
#         # else:
#         #     return self.build_notfound()

#         # c_len, self._content = self.build_content(path, base_dir)

#         # if c_len == 0:
#         #      return self.build_notfound()

#         path = request.path

#         # Tệp index.html (cho Task 1) và chat.html (cho Task 2)
#         # được xử lý bởi httpadapter, nhưng vẫn cần build
#         if path == '/':
#             path = '/index.html'

#         mime_type = self.get_mime_type(path)
#         print("[Response] {} path {} mime_type {}".format(request.method, request.path, mime_type))

#         base_dir = ""

#         # --- BẮT ĐẦU SỬA LỖI LOGIC 404 ---
#         try:
#             # Chỉ cần gọi prepare_content_type một lần.
#             # Nó sẽ tự động xử lý html, css, js, png, jpg, ico...
#             base_dir = self.prepare_content_type(mime_type)
#         except ValueError:
#             # Nếu mime_type không được hỗ trợ (vd: 'video/mp4')
#             print("[Response] Unsupported MIME type: {}".format(mime_type))
#             return self.build_notfound()
        
#         c_len, self._content = self.build_content(path, base_dir)

#         # Nếu không tìm thấy tệp (vd: /css/style_nonexistent.css)
#         if c_len == 0:
#              # Đây là lý do tại sao /index.html (khi chưa đăng nhập) bị 404
#              # Chúng ta phải loại trừ nó
#              if path == '/index.html':
#                  pass # Bỏ qua, để httpadapter quyết định (trả về 401)
#              else:
#                  return self.build_notfound()
        
#         self._header = self.build_response_header(request)

#         return self._header + self._content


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