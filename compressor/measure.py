"""Compress a few inputs, check that they come back, and print the sizes.

usage: measure.py COMPRESS DECOMPRESS
"""
import random
import subprocess
import sys
import zlib

compress, decompress = sys.argv[1:]


def run(*command, data):
    return subprocess.run(command, input=data, stdout=subprocess.PIPE, check=True, timeout=60).stdout


inputs = {
    'numbers 1 to 200,000': ''.join(f'{n}\n' for n in range(1, 200_001)).encode(),
    'one million zero bytes': bytes(1_000_000),
    'one million random bytes': random.Random(1).randbytes(1_000_000),
    'empty': b'',
}
print(f"{'input':26}{'bytes':>10}{'level':>7}{'output':>10}")
for name, data in inputs.items():
    for level in '0', '1', '6', '9':
        stream = run(compress, level, data=data)
        assert zlib.decompress(stream) == data, 'Python zlib disagrees'
        assert run(decompress, data=stream) == data, 'the proved decompressor disagrees'
        print(f'{name:26}{len(data):>10}{level:>7}{len(stream):>10}')
print('every output decompressed to its input, with decompress and with Python zlib')
