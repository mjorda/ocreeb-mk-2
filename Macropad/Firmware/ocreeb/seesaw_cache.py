import adafruit_seesaw.seesaw as sw

# Simple cache for some read queries
# It doesn't invalidate/update on write, e.g. read-write-read sequences to a reg will return wrong (old) data in the second read
class SeesawCached(sw.Seesaw):
    def __init__(self, i2c_bus, addr=0x49, drdy=None, reset=True, *, cached_modules=None, default_delay=0.008, delay=None, enable_cache=False):
        super(SeesawCached, self).__init__(i2c_bus, addr, drdy, reset)
        self._enabled = enable_cache
        self._default_delay = default_delay
        self._delay = delay # allows forcing a delay, if this is set, the read() arg is ignored
        self._cache = {}
        self._in_read = False
        self._cached_keys = []
        for mod in set(cached_modules):
            if mod == 'gpio':
                self._cached_keys.append(self._get_key(sw._GPIO_BASE, sw._GPIO_BULK))
            elif mod == 'encoder':
                for i in range(16):
                    self._cached_keys.append(self._get_key(sw._ENCODER_BASE, sw._ENCODER_POSITION + i))
            else:
                print(f"SeesawCached: unsupported module '{mod}'")

    def _get_key(self, reg_base, reg):
        return (reg_base, reg)

    def set_delay(self, delay):
        self._delay = delay

    def set_default_delay(self, delay):
        self._default_delay = delay

    def clear_cache(self):
        self._cache.clear()

    def enable_cache(self):
        self._enabled = True

    def disable_cache(self, clear=True):
        self._enabled = False
        if clear:
            self.clear_cache()

    def read(self, reg_base, reg, buf, delay=None):
        #print(f'SeesawCached: read {hex(reg_base)},{hex(reg)} e={self._enabled:d}')
        try:
            self._in_read = True

            key = self._get_key(reg_base, reg)
            if self._enabled and key in self._cache:
                buf[:] = self._cache[key]
            else:
                if self._delay is not None:
                    delay = self._delay
                elif delay is None:
                    delay = self._default_delay

                super(SeesawCached, self).read(reg_base, reg, buf, delay)

                if self._enabled and key in self._cached_keys:
                    self._cache[key] = buf.copy()
        finally:
            self._in_read = False

    # This is called by super's read(), use the _in_read flag to distinguish writes vs. the write part of a read
    def write(self, reg_base, reg, buf=None):
        #print(f'SeesawCached: write {hex(reg_base)},{hex(reg)} e={self._enabled:d} ir={self._in_read:d}')
        super(SeesawCached, self).write(reg_base, reg, buf)
