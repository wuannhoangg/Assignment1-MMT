#
# Copyright (C) 2025 pdnguyen of HCMC University of Technology VNU-HCM.
# All rights reserved.
# This file is part of the CO3093/CO3094 course.
#
# WeApRous release
#
# The authors hereby grant to Licensee personal permission to use
# and modify the Licensed Source Code for the sole purpose of studying
# while attending the course
#

"""
daemon.request
~~~~~~~~~~~~~~~~~

This module provides a Request object to manage and persist 
request settings (cookies, auth, proxies).
"""
from .dictionary import CaseInsensitiveDict
from urllib.parse import parse_qs

class Request():
    """The fully mutable "class" `Request <Request>` object,
    containing the exact bytes that will be sent to the server.

    Instances are generated from a "class" `Request <Request>` object, and
    should not be instantiated manually; doing so may produce undesirable
    effects.

    Usage::

      >>> import deamon.request
      >>> req = request.Request()
      ## Incoming message obtain aka. incoming_msg
      >>> r = req.prepare(incoming_msg)
      >>> r
      <Request>
    """
    __attrs__ = [
        "method",
        "url",
        "headers",
        "body",
        "reason",
        "cookies",
        "body",
        "routes",
        "hook",
    ]

    def __init__(self):
        #: HTTP verb to send to the server.
        self.method = None
        #: HTTP URL to send the request to.
        self.url = None
        #: dictionary of HTTP headers.
        self.headers = None
        #: HTTP path
        self.path = None        
        # The cookies set used to create Cookie header
        # self.cookies = None
        self.cookies = {}
        #: request body to send to the server.
        self.body = None
        #: Routes
        self.routes = {}
        #: Hook point for routed mapped-path
        self.hook = None

        self.body_params = {}

    def extract_request_line(self, request):
        try:
            lines = request.splitlines()
            first_line = lines[0]
            method, path, version = first_line.split()

            if '?' in path:
                path = path.split('?', 1)[0]

            if path == '/':
                path = '/index.html'
        except Exception:
            return None, None, None

        return method, path, version
             
    def prepare_headers(self, request):
        """Prepares the given HTTP headers."""
        lines = request.split('\r\n')
        headers = {}
        for line in lines[1:]:
            if ': ' in line:
                key, val = line.split(': ', 1)
                headers[key.lower()] = val
        return headers

    def prepare(self, request, routes=None):
        """Prepares the entire request with the given parameters."""

        try:
            header_part, self.body = request.split('\r\n\r\n', 1)
        except ValueError:
            header_part = request
            self.body = ""
        
        # Prepare the request line from the request header
        self.method, self.path, self.version = self.extract_request_line(header_part)
        
        # Thêm kiểm tra nếu request line không hợp lệ
        if not self.method:
            print("[Request] Invalid HTTP request line.")
            return

        # --- KẾT THÚC SỬA ĐỔI ---

        print("[Request] {} path {} version {}".format(self.method, self.path, self.version))

        #
        # @bksysnet Preapring the webapp hook with WeApRous instance
        # ...
        #
        # TODO manage the webapp hook in this mounting point
        # (Không cần code ở đây, logic này được xử lý ở httpadapter.py)
        #
        
        if not routes == {}:
            self.routes = routes
            self.hook = routes.get((self.method, self.path))
            #
            # self.hook manipulation goes here
            # ...
            #

        self.headers = self.prepare_headers(header_part) # <-- SỬA: Dùng header_part
        cookies = self.headers.get('cookie', '')
            #
            #  TODO: implement the cookie function here
            #
            # --- BẮT ĐẦU HOÀN THÀNH TODO ---
        if cookies:
            try:
                # Parse chuỗi "key1=val1; key2=val2"
                for pair in cookies.split(';'):
                    key, val = pair.strip().split('=', 1)
                    self.cookies[key] = val
                print("[Request] Cookies parsed: {}".format(self.cookies))
            except Exception as e:
                print("[Request] Error parsing cookies: {}".format(e))
            # --- KẾT THÚC HOÀN THÀNH TODO ---
            #
        
        # --- THÊM LOGIC ĐỌC BODY CHO TASK 1 ---
        # (Cần thiết cho POST /login)
        if self.method == 'POST' and self.body:
            try:
                # Parse body (vd: "username=admin&password=password")
                parsed_data = parse_qs(self.body)
                # Chuyển từ list (vd: {'username': ['admin']}) sang string
                self.body_params = {k: v[0] for k, v in parsed_data.items()}
                print("[Request] Body params parsed: {}".format(self.body_params))
            except Exception as e:
                print("[Request] Error parsing body params: {}".format(e))
        # --- KẾT THÚC THÊM LOGIC BODY ---

        return

    def prepare_body(self, data, files, json=None):
        #
        # TODO prepare the request authentication
        #
	# self.auth = ...
        """
        Safely set request body for outbound use (not used by inbound server flow).
        Kept for compatibility with the assignment skeleton.
        """
        body = ""
        if json is not None:
            import json as json_lib
            body = json if isinstance(json, str) else json_lib.dumps(json)
        elif data is not None:
            body = data if isinstance(data, str) else str(data)
        self.body = body
        self.prepare_content_length(self.body)
        return


    def prepare_content_length(self, body):
        #
        # TODO prepare the request authentication
        #
	# self.auth = ...
        if not hasattr(self, "headers") or self.headers is None:
            self.headers = {}
        self.headers["Content-Length"] = str(len(body or ""))
        return


    def prepare_auth(self, auth, url=""):
        #
        # TODO prepare the request authentication
        #
	# self.auth = ...
        return

    def prepare_cookies(self, cookies):
        if not hasattr(self, "headers") or self.headers is None:
            self.headers = {}
        if cookies:
            self.headers["Cookie"] = cookies
        return
