from daemon import Daemon
import time

LOG_FILE = "/tmp/daemon_test.log"
PID_FILE = "/tmp/daemon.pid"

class MyDaemon(Daemon):
    def __init__(self, pidfile):
        super().__init__(pidfile)
        self.log_file = open(LOG_FILE, "w+")

    def run(self):
        self.log_file.write(f"Doing stuff at {time.time()}")
        time.sleep(4)        
    
    def stop(self):
        close(self.log_file)

        # is this super().stop() ?
        self.stop()

if __name__ == "__main__":
    d = MyDaemon(PID_FILE)
    d.start()

    print("I want to")
    time.sleep(2)
    print("Some stuff")
    time.sleep(4)
    print("After this")

    time.sleep(5)
