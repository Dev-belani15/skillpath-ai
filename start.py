import argparse, os, uvicorn
p=argparse.ArgumentParser()
p.add_argument('--host',default='127.0.0.1')
p.add_argument('--port',type=int,default=int(os.environ.get('PORT','8000')))
p.add_argument('--strictPort',action='store_true')
a=p.parse_args()
uvicorn.run('main:app',host=a.host,port=a.port)
