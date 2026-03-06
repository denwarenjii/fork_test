"""Generic linux daemon base class for python 3.x."""

import sys, os, time, atexit, signal

class Daemon:
    """A generic daemon class.

    Usage: subclass the daemon class and override the run() method."""

    def __init__(self, pidfile): self.pidfile = pidfile
    
    def daemonize(self):
        """Deamonize class. UNIX double fork mechanism."""

        try:
            # create a pipe to signal the grandchild creation
            (read, write) = os.pipe()
            pid = os.fork()
            if pid > 0:
                # close the write end of the pipe
                os.close(write)

                # FIXME: magic number. what maximum size for a string
                # representing a PID?

                try:
                    pid_bytes = os.read(read, 1024)
                    if len(pid_bytes) == 0:
                        sys.exit(1)

                    grandchild_pid = int(pid_bytes)
                    
                    # close the read end of the pipe
                    os.close(read)
                except OSError as err: 
                    sys.stderr.write('fork #2 failed: {0}\n'.format(err))
                    sys.exit(1)

                # DON'T exit first parent
                return
        except OSError as err: 
            sys.stderr.write('fork #1 failed: {0}\n'.format(err))
            sys.exit(1)

        # close the read end of the pipe
        os.close(read)
    
        # decouple from parent environment
        os.chdir('/')
        os.setsid()
        os.umask(0)

        # do second fork
        try: 
            pid = os.fork() 
            if pid > 0:
                os.write(write, str(pid).encode())

                # close the write end of the pipe
                os.close(write)

                # exit from second parent
                os._exit(0)
        except OSError as err: 
            sys.stderr.write('fork #2 failed: {0}\n'.format(err))
            os._exit(1)
    
        # redirect standard file descriptors
        si = open(os.devnull, 'r')
        so = open(os.devnull, 'a+')
        se = open(os.devnull, 'a+')
    
        # write pidfile
        pid = str(os.getpid())
        with open(self.pidfile, 'w') as f:
            f.write(pid)

        os.dup2(si.fileno(), sys.stdin.fileno())
        os.dup2(so.fileno(), sys.stdout.fileno())
        os.dup2(se.fileno(), sys.stderr.fileno())

        atexit.register(os.remove, self.pidfile)

        self.run()
        sys.exit(0)

    def start(self):
        """Start the daemon."""

        # Check for a pidfile to see if the daemon already runs
        try:
            # FIXME: this is a race condition
            with open(self.pidfile,'r') as pf:
                pid = int(pf.read())
        except IOError:
            pid = None
    
        if pid is not None:
            message = "pidfile {0} already exist. " + \
                    "Daemon already running?\n"
            sys.stderr.write(message.format(self.pidfile))
            # NOTE: i don't think this should exit. for example, say
            # we have some client and server and the script should
            # automatically start the server in the background and
            # interact with it
            sys.exit(1)
        else:
            # Start the daemon
            self.daemonize()

    def stop(self):
        """Stop the daemon."""

        # Get the pid from the pidfile
        try:
            with open(self.pidfile,'r') as pf:
                pid = int(pf.read())
        except IOError:
            pid = None
    
        if pid is None:
            message = "pidfile {0} does not exist. " + \
                    "Daemon not running?\n"
            sys.stderr.write(message.format(self.pidfile))
            return # not an error in a restart

        def process_exists(pid):
            # check if the process has exited
            try:
                # raises an exception if pid is not running
                os.kill(pid, 0)
                return True
            except OSError as err:
                return False

        # Try killing the daemon process    
        try:
            # FIXME: magic number
            for _ in range(10):
                # send termination signal
                os.kill(pid, signal.SIGTERM)

                # check if the process has exited
                if not process_exists(pid):
                    break

                time.sleep(1)

            # force kill pid
            os.kill(pid, signal.SIGKILL)
        except OSError as err:
            # e = str(err.args)
            if not process_exists(pid):
                # FIXME: this is a race condition
                if os.path.exists(self.pidfile):
                    os.remove(self.pidfile)
            else:
                print(str(err.args))
                sys.exit(1)

    def restart(self):
        """Restart the daemon."""
        self.stop()
        self.start()

    def run(self):
        """You should override this method when you subclass Daemon.
        
        It will be called after the process has been daemonized by 
        start() or restart()."""
