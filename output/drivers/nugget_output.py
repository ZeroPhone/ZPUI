from serial import Serial
from mock import Mock
from threading import Lock
from output.output import OutputDevice
from output.drivers.luma_driver import LumaScreen, BacklightManager
try:
    from ..output import GraphicalOutputDevice, CharacterOutputDevice, get_default_font, lines_to_image
except ModuleNotFoundError:
    from output import GraphicalOutputDevice, CharacterOutputDevice, get_default_font, lines_to_image

from zpui_lib.helpers import BackgroundRunner

function_mock = lambda *a, **k: True
device_mock = type("Nugget", (), {"mode":'1', "size":(128, 64), "display": function_mock, "hide": function_mock, "show": function_mock, "real":False})

class Screen(LumaScreen, OutputDevice):
    """An object that provides high-level functions for interaction with display. It contains all the high-level logic and exposes an interface for system and applications to use."""

    input_attach = True

    def __init__(self, uart="/dev/ttyACM0", ser_speed=1000000, serial_timeout=0.1, **kwargs):
        self.serial = Serial(uart, ser_speed, timeout=serial_timeout)
        self.serial.write(0x04)
        self.serial.write(0x0d)
        self.busy_flag = Lock()
        self.width = 128
        self.height = 64
        self.default_font, font_size = get_default_font(self.width, self.height)
        self.char_height, self.char_width = font_size
        self.cols = self.width // self.char_width
        self.rows = self.height // self.char_height
        self.device_mode = "1"
        self.device = device_mock
        BacklightManager.init_backlight(self, **kwargs)
        #self.br = BackgroundRunner(self.serial_read)
        #self.br.run()

    def serial_read(self):
        from time import sleep
        while True:
            b = self.serial.read(1)
            while b != None:
                #print(b.decode("ascii"), end='')
                b = self.serial.read(1)
            sleep(0.1)

    def display_image(self, image):
        with self.busy_flag:
            b = image.tobytes()
            #for arg in args:
            #    arg = arg[:self.cols].ljust(self.cols)
            #with self.serial:
            self.serial.write(b'D')
            #print(len(b))
            #print(b)
            self.serial.write(b)
            self.serial.write(b'\r')

    def activate_backlight(self):
        pass

    def deactivate_backlight(self):
        pass

    def init_display(self, **kwargs):
        """Initializes SH1106 controller. """
        pass
        """
        try:
            self.device = sh1106(self.serial, width=self.width, height=self.height, rotate=self.rotate)
            self.device.real = True
        except:
            self.device = device_mock
        self.reattach_callback = self.reinit_display
        """

    def reinit_display(self):
        pass
        """
        try:
            self.device = sh1106(self.serial, width=self.width, height=self.height, rotate=self.rotate)
            self.device_mode = self.device.mode
            self.device.real = True
            self.device.show()
        except:
            self.device = device_mock
        else:
            self.display_image(self.current_image)
        #self.device = sh1106(self.serial, width=self.width, height=self.height, rotate=self.rotate)
        """
