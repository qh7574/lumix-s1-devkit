def span_writer(span, timing, out, json, os):
    """Cache immutable prefixes and publish complete compatible JSON snapshots."""
    class FrozenDict(dict):
        def denied(self, *args, **kwargs):
            raise TypeError('completed span history is immutable')
        __setitem__ = __delitem__ = clear = pop = popitem = setdefault = update = __ior__ = denied

    class History(list):
        """Append-only history whose completed rows are detached immutable snapshots."""
        def __init__(self, rows):
            super().__init__(rows)
            self.sealed = 0
            self.prefix = b'['
        def __setitem__(self, index, value):
            if isinstance(index, slice):
                start, stop, step = index.indices(len(self))
                if (step == 1 and start < self.sealed) or any(item < self.sealed for item in range(start, stop, step)):
                    raise TypeError('completed span history is immutable')
            elif not isinstance(index, int) or (index if index >= 0 else len(self)+index) < self.sealed:
                raise TypeError('completed span history is immutable')
            super().__setitem__(index, value)
        def denied(self, *args, **kwargs):
            raise TypeError('span history is append-only')
        __delitem__ = clear = pop = remove = insert = reverse = sort = __imul__ = denied
        def seal(self):
            end = max(0, len(self)-1)
            if end > self.sealed:
                parts = []
                for index in range(self.sealed, end):
                    frozen = freeze(self[index])
                    raw = encode(frozen)
                    list.__setitem__(self, index, frozen)
                    parts.append(raw)
                self.prefix += (b',' if self.sealed else b'') + b','.join(parts)
                self.sealed = end
        def encoded(self):
            self.seal()
            has_tail = len(self) > self.sealed
            tail = (b',' if self.sealed else b'') + encode(self[-1]) if has_tail else b''
            return self.prefix + tail + b']'

    def freeze(value):
        if isinstance(value, dict):
            return FrozenDict((key, freeze(item)) for key, item in value.items())
        if isinstance(value, (list, tuple)):
            return tuple(freeze(item) for item in value)
        return value

    def encode(value):
        return json.dumps(value, separators=(',', ':')).encode('ascii')

    record = span.policy.record
    histories = []
    for container, key in ((record, 'transport_stops'), (record, 'runs'),
                           (record['inherited_watch_v12'], 'raw_attempts')):
        history = History(container[key])
        container[key] = history
        histories.append(history)

    def mapping(obj):
        fields = []
        for key, value in obj.items():
            if isinstance(value, History):
                part = value.encoded()
            elif key == 'inherited_watch_v12':
                part = mapping(value)
            else:
                part = encode(value)
            fields.append(encode(key)+b':'+part)
        return b'{'+b','.join(fields)+b'}'

    def verify():
        # The normal encoder is the oracle for the optimized complete snapshot.
        if mapping(record) != encode(record):
            raise ValueError('optimized and full JSON differ')

    verify()
    target = str(out / 'response-span-v12.json')
    temporary = target + '.tmp'
    def save():
        with timing.measure('span_serialize_wall'):
            payload = mapping(record) + b'\n'
        with timing.measure('span_file_lifecycle_wall'):
            fd = os.open(temporary, os.O_WRONLY|os.O_CREAT|os.O_EXCL, 0o666)
            try:
                remaining = memoryview(payload)
                while remaining:
                    count = os.write(fd, remaining)
                    if count <= 0:
                        raise OSError('short response span write')
                    remaining = remaining[count:]
            finally:
                os.close(fd)
            os.replace(temporary, target)
    return save, verify
