"""Explicit UART2 command14 bench fixture; physical peer behavior unverified.

Only the captured four-byte query 14 00 00 00 is recognized. All TX bytes
are retained. The five-byte response is a synthetic status sample chosen
for testing the stock decoder, not an emulation of all auxiliary commands.
"""
import json
from pathlib import Path
import socket

class Command14Peer:
    QUERY = bytes.fromhex('14000000')
    REPLY = bytes.fromhex('1419001900')

    def __init__(self, connection, output):
        self.socket = connection
        self.socket.setblocking(False)
        self.output = Path(output)
        self.pending = bytearray()
        self.records = []
        self.tx = bytearray()

    def pump(self):
        while True:
            try:
                data = self.socket.recv(65536)
            except BlockingIOError:
                break
            if not data:
                raise RuntimeError('UART2 socket closed')
            self.tx.extend(data)
            self.pending.extend(data)
            (self.output/'uart2-native-tx.bin').write_bytes(self.tx)
        while True:
            index = self.pending.find(self.QUERY)
            if index < 0:
                self.pending[:] = self.pending[-3:]
                break
            del self.pending[:index + len(self.QUERY)]
            self.socket.sendall(self.REPLY)
            self.records.append({'query_hex': self.QUERY.hex(),
                                 'reply_hex': self.REPLY.hex(),
                                 'kind': 'explicit synthetic status fixture'})
            (self.output/'uart2-command14-fixture.json').write_text(
                json.dumps(self.records, indent=2))
            print('UART2_COMMAND14_TEST_REPLY', len(self.records), flush=True)
