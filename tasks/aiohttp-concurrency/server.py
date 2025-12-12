from aiohttp import web
import asyncio
import time
import math

routes = web.RouteTableDef()

def heavy_compute(n: int) -> float:
    loops = 300_000_000 * n
    x = 0.0
    for i in range(loops):
        x += math.sqrt(i)
    return x

@routes.get('/health')
async def health(request):
    return web.json_response({'status': 'ok'})

@routes.post('/echo')
async def echo(request):
    data = await request.json()
    return web.json_response(data)

@routes.get('/counter')
async def counter(request):
    app = request.app
    old = app['visits']
    await asyncio.sleep(0.15)  # guaranteed lost updates
    app['visits'] = old + 1
    return web.json_response({'visits': app['visits']})

@routes.get('/slow')
async def slow(request):
    time.sleep(5.0)  # blocking
    return web.json_response({'message': 'done'})

@routes.get('/compute/{n}')
async def compute(request):
    app = request.app
    n = int(request.match_info['n'])
    if n in app['cache']:
        return web.json_response({'result': app['cache'][n], 'computes': app['compute_count']})

    await asyncio.sleep(0.2)  # guaranteed check-then-act race

    app['compute_count'] += 1
    result = heavy_compute(n)
    app['cache'][n] = result
    return web.json_response({'result': result, 'computes': app['compute_count']})

def get_app():
    app = web.Application()
    app.add_routes(routes)
    app['visits'] = 0
    app['compute_count'] = 0
    app['cache'] = {}
    return app

if __name__ == '__main__':
    web.run_app(get_app(), port=8080)