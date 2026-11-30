"""Serve app.server with a stub builder that ends every build `failed`, for interface tests. usage: stub_server.py <stage dir> <port>"""
import sys, asyncio; sys.path.insert(0, sys.argv[1])
from app.server import create_app
import uvicorn
def start(store, domain, epoch):
    b = store.claim_build(domain, epoch)
    if b: asyncio.get_running_loop().call_later(.3, lambda: store.finish_build(domain, epoch, b["number"], False))
uvicorn.run(create_app(None, start), host="127.0.0.1", port=int(sys.argv[2]), log_level="warning", access_log=False, http="h11")
