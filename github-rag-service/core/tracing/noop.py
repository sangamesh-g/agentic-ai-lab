

class NoOpTracing:

    def start_trace(self, **kwargs):
        return None

    def end_trace(self, *args, **kwargs):
        pass

    def start_span(self, *args, **kwargs):
        return None

    def end_span(self, *args, **kwargs):
        pass