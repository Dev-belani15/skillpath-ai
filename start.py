"""Run a local demo (loopback), or bind on the platform-supplied PORT."""
import argparse
import os
import uvicorn

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--port', type=int, default=int(os.environ.get('PORT', '8000')))
    parser.add_argument('--host', default=os.environ.get('HOST', '0.0.0.0' if 'PORT' in os.environ else '127.0.0.1'))
    parser.add_argument('--strictPort', action='store_true', help=argparse.SUPPRESS)
    args = parser.parse_args()
    uvicorn.run('app.main:app', host=args.host, port=args.port, proxy_headers=True)
