from time import perf_counter


class Profiler:
    def __init__(self):
        self.timings = {}

    def start(self, name: str):
        self.timings[name] = {
            "start": perf_counter(),
            "elapsed": 0,
        }

    def stop(self, name: str):
        self.timings[name]["elapsed"] = (
            perf_counter()
            - self.timings[name]["start"]
        )

    def report(self):
        print("\n========== Pipeline ==========")

        total = 0

        for name, data in self.timings.items():
            elapsed = data["elapsed"]
            total += elapsed
            print(f"{name:<30} {elapsed:.3f}s")

        print("------------------------------")
        print(f"{'Total':<30} {total:.3f}s")
        print("==============================\n")