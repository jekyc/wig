import json, os, subprocess, sys, tempfile, threading, unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


class Site(BaseHTTPRequestHandler):
	def do_GET(self):
		if self.path != '/':
			return self.send_error(404)

		self.send_response(200)
		self.send_header('Content-Type', 'text/html')
		if self.server.cookie:
			self.send_header('Set-Cookie', self.server.cookie + '=1')
		self.end_headers()
		self.wfile.write(('<title>%s</title>' % self.server.title).encode())

	def log_message(self, *args):
		pass


class UrlListTest(unittest.TestCase):
	def _serve(self, title, cookie=None):
		server = ThreadingHTTPServer(('127.0.0.1', 0), Site)
		server.title, server.cookie = title, cookie
		threading.Thread(target=server.serve_forever, daemon=True).start()
		self.addCleanup(server.server_close)
		self.addCleanup(server.shutdown)
		return 'http://127.0.0.1:%d' % server.server_port

	def test_each_url_is_scanned_with_an_empty_cache(self):
		tmp = tempfile.TemporaryDirectory()
		self.addCleanup(tmp.cleanup)
		urls = os.path.join(tmp.name, 'urls.txt')
		cache_dir = os.path.join(tmp.name, 'cache')
		report = os.path.join(tmp.name, 'report.json')

		with open(urls, 'w') as handle:
			handle.write(self._serve('first', cookie='only_on_first') + '\n')
			handle.write(self._serve('second') + '\n')

		result = subprocess.run(
			[sys.executable, 'wig.py', '-l', urls, '-d', '--cache_dir', cache_dir, '-w', report],
			cwd=ROOT, capture_output=True, text=True, timeout=120)

		self.assertEqual(result.returncode, 0, result.stderr)
		with open(report) as handle:
			sites = [site['site_info'] for site in json.load(handle)]
		self.assertEqual([site['title'] for site in sites], ['first', 'second'])
		self.assertEqual([site['cookies'] for site in sites], [['only_on_first'], []])
		self.assertEqual(len(os.listdir(cache_dir)), 2)


if __name__ == '__main__':
	unittest.main()
