from serial import Serial
from time import sleep

try:
    from input.drivers.skeleton import InputSkeleton, KEY_PRESSED, KEY_RELEASED
except ImportError:
    from skeleton import InputSkeleton, KEY_PRESSED, KEY_RELEASED

from zpui_lib.helpers import setup_logger
logger = setup_logger(__name__, "warning")

class InputDevice(InputSkeleton):
    """Class that has all the screen control functions and defines"""
    serial = None

    default_letter_mapping = {
        "u":"KEY_UP",
        "d":"KEY_DOWN",
        "l":"KEY_LEFT",
        "r":"KEY_RIGHT",
        "e":"KEY_ENTER",
    }
    default_mapping = list(set(default_letter_mapping.values()))

    stop_flag = False

    def __init__(self, uart=None, ser_speed=None, **kwargs):
        if uart:
            self.serial = Serial(ser_port, ser_speed)
        # otherwise, uart needs to be attached from nugget_output driver
        self.sleep_interval = 0.1
        InputSkeleton.__init__(self, **kwargs)

    def attach_output(self, output):
        self.serial = output.serial
        self.output = output

    def init_hw(self):
        return True

    def runner(self):
        while not self.stop_flag:
            try:
                self.runner_simple()
            except IOError:
                logger.warning("Nugget device detached")
            if self.stop_flag:
                break
            # loop that waits until the device is detected again
            while not self.stop_flag:
                if self.probe_hw():
                    # device found
                    logger.warning("Nugget device reattached")
                    #self.reattach_callbacks() # skeleton-defined funni thing - trading structure for UX
                    break # goes to the start of the loop
                sleep(1)

    def runner_simple(self):
        """Starts listening on the input device. Initialises the IO expander and runs either interrupt-driven or polling loop."""
        self.stop_flag = False
        data = []
        while not self.stop_flag:
            if self.serial != None:
                b = self.serial.read(1)
                while (b != None and b != ''):
                    b = b.decode("ascii")
                    if b != '\r':
                        data.append(b)
                    if b == "\n":
                        self.process_data(data)
                        data = []
                    b = self.serial.read(1)
                #if data
            sleep(0.1)

    def process_data(self, data):
        if len(data) > 4:
            logger.debug(f"Discarding data {repr(data[:-4])}")
            data = data[-4:]
        #print(repr(data))
        if data[-1] != "\n" and data[0] != "B":
            logger.error(f"Weird data {repr(data)}")
            return
        key = self.default_letter_mapping.get(data[1], "KEY_NONE")
        state = KEY_PRESSED if data[2] == 'd' else KEY_RELEASED
        self.send_key(key, state=state)


