import asyncio
from friday.brain.graph import compile_graph
from langgraph.checkpoint.memory import MemorySaver

async def test():
    brain = compile_graph(checkpointer=MemorySaver())
    inputs = {'user_text': 'test', 'files': [], 'audio_verified': True}
    print('Starting stream...')
    async for e in brain.astream_events(inputs, config={'configurable': {'thread_id': '123'}}, version='v2'):
        print(e['event'], e.get('name'))
    print('Done!')

if __name__ == '__main__':
    asyncio.run(test())
