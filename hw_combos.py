from zpui_lib.helpers import setup_logger
from zpui_lib.libs.hw import i2cports
import unittest

logger = setup_logger(__name__, "info")

def update_driver(device_config, user_config, device):
    # looking for input/output driver entries that modify the base driver
    update = None
    drivers = user_config[device]
    if not drivers: # empty list, i.e. when "input" or "output" only had kwargs in them
        # as such, nothing to do
        return device_config
    if isinstance(drivers, str):
        # one driver and it's just a string - can't impact anything
        drivers = [drivers]
    elif isinstance(drivers, dict):
        # one driver
        drivers = [drivers]
    if isinstance(drivers, list):
        for driver in drivers:
            if isinstance(driver, dict) and driver["driver"] == 0: # special case value for modifying the OG driver
                # modification!
                for key in driver:
                    # is the driver ready for modification? if not, make it ready
                    if isinstance(device_config, str):
                        device_config = {"driver":device_config}
                    if key == "driver": continue
                    device_config[key] = driver[key]
            else:
                # simply append the user-specified driver to the base config
                if isinstance(device_config, (str, dict)):
                    device_config = [device_config]
                device_config.append(driver)
    logger.info("{} config expanded into {} using {}".format(repr(device), repr(device_config), repr(user_config)))
    return device_config

def set_status_bar_height(config, height):
    if "app_manager" not in config:
        config["app_manager"] = {}
    if "status_bar_height" not in config["app_manager"]:
        config["app_manager"]["status_bar_height"] = height
        logger.info("Set status bar height to {}".format(height))
    else:
        logger.info("Tried to set status bar height to {}, but it's already {}".format(height, config["app_manager"]["status_bar_height"]))

def update_config(config, input_config, output_config):
    # looking out for modifications to the proposed config
    if "input" in config:
        input_config = update_driver(input_config, config, "input")
    if "output" in config:
        output_config = update_driver(output_config, config, "output")
    return input_config, output_config

def get_io_configs(config, use_dt = True):
    if "device" in config:
        logger.debug("getting config for device {}, starting from {}".format(config["device"], config))
        if "i2c" not in config and use_dt: # i2c port autodetection
            try:
                main_i2c_port = i2cports.get_main_port()
            except:
                logger.error("I2C ports not found, can't autodetect")
            else:
                config["i2c"] = main_i2c_port # can't be worse than the default, can it?
        device = config["device"]
        if isinstance(device, str):
            device_name = device
        else:
            device_name = device["driver"]
        device_fun = devices[device_name]
        input_config, output_config = device_fun(config)
        input_config, output_config = update_config(config, input_config, output_config)
        logger.info("created configs, input: {}, output: {}".format(input_config, output_config))
        # TODO merge 'device' and 'input'/'output' configs!!
        return input_config, output_config, device_name
    else:
        if "input" not in config:
            raise ValueError("No 'device' or 'input' section found in config - an input device is required!")
        if "output" not in config:
            raise ValueError("No 'device' or 'output' section found in config - an output device is required!")
        return config["input"], config["output"], None

def config_emulator(config):
    io = ["pygame_input", "pygame_emulator"]
    if "resolution" in config:
        res_str = config["resolution"]
        sep = "x" if "x" in res_str else None
        sep = "*" if "*" in res_str else sep
        if not sep:
            raise ValueError("The 'resolution' parameter needs to be in WIDxHEI or WID*HEI format! Got: {}".format(res_str))
        width, height = map(int, res_str.split(sep))
        io[1] = {"driver":io[1]}
        io[1]["width"] = width
        io[1]["height"] = height
    if "mode" in config:
        if not isinstance(io[1], dict):
            io[1] = {"driver":io[1]}
        io[1]["mode"] = str(config["mode"]) # str is fix for mode "1"
    elif "ui_color" in config or "ui-color" in config:
        # enabling RGB if UI color is requested
        if not isinstance(io[1], dict):
            io[1] = {"driver":io[1]}
        io[1]["mode"] = "RGB"
    if "scale" in config:
        if not isinstance(io[1], dict):
            io[1] = {"driver":io[1]}
        io[1]["scale"] = int(config["scale"]) # making sure scale parameter is an int
    if "resolution" in config:
        if height >= 240:
            set_status_bar_height(config, 30)
    return io

def config_zpog(config):
    io = ["custom_i2c", "sh1106"]
    if "i2c" in config:
        io[0] = {"driver":io[0]}
        io[0]["bus"] = int(config.get("i2c", 1))
        io[1] = {"driver":io[1]}
        io[1]["port"] = int(config.get("i2c", 1))
    return io

def config_nugget(config):
    io = ["nugget_input", "nugget_output"]
    if "uart" in config:
        io[0] = [{"driver":io[0]}]
        io[0][0]["uart"] = config.get("uart", None)
        io[1] = {"driver":io[1]}
        io[1]["uart"] = config.get("uart", None)
    return io

def config_adafruit_plate(config):
    io = ["adafruit_plate", "adafruit_plate"]
    if "i2c" in config:
        io[0] = {"driver":io[0]}
        io[0]["bus"] = int(config.get("i2c", 1))
        io[1] = {"driver":io[1]}
        io[1]["bus"] = int(config.get("i2c", 1))
    return io

def rotate_zpui_bc(io, config):
    i, o = io
    rotate = config["device"]["rotate"].upper()[0]
    if rotate not in "NESW":
        logger.error("Faulty rotate received ({}), doing North rotation as default".format(repr(config["device"]["rotate"])))
        rotate = "N"
    # we rotate the buttons, for now
    mappings = {
        "N":n_mapping,
        "E":e_mapping,
        "S":s_mapping,
        "W":w_mapping,
    }
    if isinstance(i, str):
        i = {"driver":i}
    i["mapping"] = mappings[rotate]
    io = i, o
    return io

def config_zpui_bc_v1_qwiic(config):
    io = ({"driver":"pcf8574", "addr":0x3f}, {"driver":"sh1106", "hw":"i2c"})
    if "i2c" in config:
        io[0]["bus"] = int(config.get("i2c", 1))
        io[1]["port"] = int(config.get("i2c", 1))
    if isinstance(config["device"], dict):
        if "rotate" in config["device"]:
            io = rotate_zpui_bc(io, config)
    return io

def config_zpui_bc_v1(config):
    io = ({"driver":"pi_gpio", "button_pins":[27, 25, 24, 17, 23, 5, 22, 18]}, {"driver":"sh1106", "hw":"i2c"})
    if "i2c" in config:
        io[1]["port"] = int(config.get("i2c", 1))
    if isinstance(config["device"], dict):
        if "rotate" in config["device"]:
            io = rotate_zpui_bc(io, config)
    return io

def config_waveshare_oled_hat(config):
    io = ({"driver":"pi_gpio", "button_pins":[6, 21, 26, 20, 19, 5, 16, 13]}, {"driver":"sh1106", "hw":"spi", "dc":24, "rst":25})
    if "screen_hw" in config:
        if config["screen_hw"] == "i2c":
            io[1]["hw"] = "i2c"
            io[1].pop("dc")
    if "i2c" in config:
        io[1]["port"] = int(config.get("i2c", 1))
    if isinstance(config["device"], dict):
        if "rotate" in config["device"]:
            io = rotate_zpui_bc(io, config)
    return io

def config_adafruit_oled_bonnet(config):
    io = ({"driver":"pi_gpio", "button_pins":[17, 22, 27, 23, 4, 5, 6]}, {"driver":"sh1106", "hw":"i2c"})
    if "i2c" in config:
        io[1]["port"] = int(config.get("i2c", 1))
    # double untested lol
    if isinstance(config["device"], dict):
        if "rotate" in config["device"]:
            io = rotate_zpui_bc(io, config)
    return io

def config_waveshare_lcd_hat(config):
    io = (
            {"driver":"pi_gpio", "button_pins":[6, 19, 5, 26, 13, 21, 16, 20]},
            {"driver":"st7789", "hw":"spi", "dc":25, "rst":27, "backlight_pin": 24}
    )
    # button rotate can be implemented sometime later when relevant
    """if isinstance(config["device"], dict):
        if "rotate" in config["device"]:
            io = rotate_zpui_bc(io, config)"""
    set_status_bar_height(config, 30)
    return io

def config_beepy(config):
    # by default, the pcf driver is used as a backup, same config as the ZPUI businesscard
    # this allows using the ZPUI businesscard as a backup for the Blepis touchpad
    io = [{"driver":"pcf8574", "addr":0x3f}, {"driver":"beepy_fb", "fb_num":1}]
    if "fb_num" in config:
        io[1]["fb_num"] = config.get("fb_num", 1)
    if "i2c" in config:
        io[0]["bus"] = int(config.get("i2c", 1))
    io[0] = [io[0]]
    io[0].append({"driver":"beepy_hid"})
    set_status_bar_height(config, 30)
    return io
    # once all known Blepises are migrated to use `device: blepis`, remove above block:
    """
    io = [{"driver":"beepy_hid"}, {"driver":"beepy_fb", "fb_num":1}]
    if "fb_num" in config:
        io[1]["fb_num"] = config.get("fb_num", 1)
    set_status_bar_height(config, 30)
    return io
    """

def config_blepis(config):
    # by default, the pcf driver is used as a backup, same config as the ZPUI businesscard
    # this allows using the ZPUI businesscard as a backup for the Blepis touchpad
    io = [{"driver":"pcf8574", "addr":0x3f}, {"driver":"beepy_fb", "fb_num":1}]
    if "fb_num" in config:
        io[1]["fb_num"] = config.get("fb_num", 1)
    if "i2c" in config:
        io[0]["bus"] = int(config.get("i2c", 1))
    io[0] = [io[0]]
    io[0].append({"driver":"beepy_hid"})
    set_status_bar_height(config, 30)
    return io

def config_colorberry(config):
    io = [{"driver":"beepy_hid"}, {"driver":"beepy_fb", "fb_num":1, "force_color":True}]
    if "fb_num" in config:
        io[1]["fb_num"] = config.get("fb_num", 1)
    set_status_bar_height(config, 30)
    return io

def config_snowdive(config):
    """
    For now, the config is indistinguishable from blepis.
    This will change, however.
    """
    i, o = config_blepis(config)
    i[1]["map_q20"] = False
    return i, o

n_mapping = [
        "KEY_UP",
        "KEY_PROG2",
        "KEY_RIGHT",
        "KEY_F3",
        "KEY_DOWN",
        "KEY_LEFT",
        "KEY_F4",
        "KEY_ENTER",
]
e_mapping = [
        "KEY_LEFT",
        "KEY_PROG2",
        "KEY_UP",
        "KEY_F3",
        "KEY_RIGHT",
        "KEY_DOWN",
        "KEY_F4",
        "KEY_ENTER",
]
s_mapping = [
        "KEY_DOWN",
        "KEY_PROG2",
        "KEY_LEFT",
        "KEY_F4",
        "KEY_UP",
        "KEY_RIGHT",
        "KEY_F3",
        "KEY_ENTER",
]
w_mapping = [
        "KEY_RIGHT",
        "KEY_PROG2",
        "KEY_DOWN",
        "KEY_F4",
        "KEY_LEFT",
        "KEY_UP",
        "KEY_F3",
        "KEY_ENTER",
]

devices = {
  "emulator":config_emulator,
  "zerophone_og":config_zpog,
  "adafruit_plate":config_adafruit_plate,
  "zpui_bc_v1_qwiic":config_zpui_bc_v1_qwiic,
  "zpui_bc_v1":config_zpui_bc_v1,
  "waveshare_oled_hat":config_waveshare_oled_hat,
  "waveshare_lcd_13_hat":config_waveshare_lcd_hat,
  "adafruit_oled_bonnet":config_adafruit_oled_bonnet,
  "beepy":config_beepy,
  "blepis":config_blepis,
  "colorberry":config_colorberry,
  "snowdive":config_snowdive,
  "nugget":config_nugget,
}


#
#
#
# Breakage of any of these tests
# must be considered very carefully
#
#
#

class TestCombination(unittest.TestCase):

    def test_simple(self):
        """tests that it runs when a device isn't provided"""
        config = {"input":"test1", "output":"test2"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == "test1")
        assert(o == "test2")

    def test_emulator(self):
        """tests that it runs when a device isn't provided"""
        config = {"device":"emulator"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == "pygame_input")
        assert(o == "pygame_emulator")

    def test_zpog(self):
        """tests that zpog config parses"""
        config = {"device":"zerophone_og"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(o == "sh1106")
        assert(i == "custom_i2c")

    def test_adafruit_plate(self):
        """tests that adafruit plate config parses"""
        config = {"device":"adafruit_plate"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(o == "adafruit_plate")
        assert(i == "adafruit_plate")

    def test_zpbc1q(self):
        """tests that it zp businesscard v1 qwiic config parses"""
        config = {"device":"zpui_bc_v1_qwiic"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == {'driver': 'pcf8574', 'addr': 63})
        assert(o == {'driver': 'sh1106', 'hw': 'i2c'})

    def test_zpbc1q_rotate(self):
        """tests that it zp businesscard v1 qwiic config with rotation parses"""
        config = {"device":{"driver":"zpui_bc_v1_qwiic", "rotate":"N"}}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i['driver'] == 'pcf8574')
        assert(i['addr'] == 63)
        assert(i['mapping'] == n_mapping)
        assert(o == {'driver': 'sh1106', 'hw': 'i2c'})

    def test_zpbc1_rotate(self):
        """tests that it zp businesscard v1 config with rotation parses"""
        config = {"device":{"driver":"zpui_bc_v1", "rotate":"N"}}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i['driver'] == 'pi_gpio')
        assert(i['mapping'] == n_mapping)
        assert(o == {'driver': 'sh1106', 'hw': 'i2c'})

    def test_zpbc1(self):
        """tests that it zp businesscard v1 config parses"""
        config = {"device":"zpui_bc_v1"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == {'driver': 'pi_gpio', 'button_pins': [27, 25, 24, 17, 23, 5, 22, 18]})
        assert(o == {'driver': 'sh1106', 'hw': 'i2c'})

    def test_mods_drivers(self):
        config = {"device":"emulator", "input":{"driver":0, "test1":"test2"}}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == {'driver': 'pygame_input', 'test1': 'test2'})
        assert(o == 'pygame_emulator')

    def test_mods_and_adds_drivers(self):
        config = {"device":"emulator", "input":[{"driver":0, "test1":"test2"}, "test3"], "output":[{"driver":0, "test4":"test5"}, "test6"]}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == [{'driver': 'pygame_input', 'test1': 'test2'}, 'test3'])
        assert(o == [{'driver': 'pygame_emulator', 'test4': 'test5'}, 'test6'])

    def test_zpbc1_i2cbus(self):
        """tests that it zp businesscard v1 config can be modded with i2c"""
        config = {"device":"zpui_bc_v1", "i2c":"2"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == {'driver': 'pi_gpio', 'button_pins': [27, 25, 24, 17, 23, 5, 22, 18]})
        assert(o == {'driver': 'sh1106', 'hw': 'i2c', 'port': 2})

    def test_zpbc1q_i2cbus(self):
        """tests that it zp businesscard v1 qwiic config parses"""
        config = {"device":"zpui_bc_v1_qwiic", "i2c":"2"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == {'driver': 'pcf8574', 'addr': 63, 'bus': 2})
        assert(o == {'driver': 'sh1106', 'hw': 'i2c', 'port': 2})

    def test_waveshare_lcd(self):
        """tests that zp waveshare 1.3" 240x240 lcd hat config works"""
        config = {"device":"waveshare_lcd_13_hat"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == {"driver":"pi_gpio", "button_pins":[6, 19, 5, 26, 13, 21, 16, 20]})
        assert(o == {"driver":"st7789", "hw":"spi", "dc":25, "rst":27, "backlight_pin": 24})

    def test_waveshare_oled(self):
        """tests that zp waveshare oled hat config works"""
        config = {"device":"waveshare_oled_hat"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == {'driver': 'pi_gpio', 'button_pins': [6, 21, 26, 20, 19, 5, 16, 13]})
        assert(o == {'driver': 'sh1106', 'hw': 'spi', 'dc': 24, 'rst': 25})

    def test_waveshare_oled_i2c(self):
        """tests that waveshare oled hat config with screen hw parses"""
        config = {"device":"waveshare_oled_hat", "screen_hw":"i2c"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == {'driver': 'pi_gpio', 'button_pins': [6, 21, 26, 20, 19, 5, 16, 13]})
        assert(o == {'driver': 'sh1106', 'hw': 'i2c', "rst": 25})

    def test_adafruit_oled_bonnet(self):
        """tests that adafruit oled bonnet config parses"""
        config = {"device":"adafruit_oled_bonnet"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == {"driver":"pi_gpio", "button_pins":[17, 22, 27, 23, 4, 5, 6]})
        assert(o == {'driver': 'sh1106', 'hw': 'i2c'})

    def test_zpog_i2cbus(self):
        """tests that zpog config parses"""
        config = {"device":"zerophone_og", "i2c": "2"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(o == {"driver": "sh1106", "port": 2})
        assert(i == {"driver":"custom_i2c", "bus": 2})

    def test_adafruit_plate_i2cbus(self):
        """tests that adafruit_palte config parses with an i2c bus"""
        config = {"device":"adafruit_plate", "i2c": "3"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(o == {"driver": "adafruit_plate", "bus": 3})
        assert(i == {"driver": "adafruit_plate", "bus": 3})

    def test_emulator_resolution(self):
        """tests that it runs with emulator driver and resolution provided"""
        config = {"device":"emulator", "resolution":"400x240"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == "pygame_input")
        assert(o == {'driver': 'pygame_emulator', 'width': 400, 'height': 240})
        config = {"device":"emulator", "resolution":"400*240"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == "pygame_input")
        assert(o == {'driver': 'pygame_emulator', 'width': 400, 'height': 240})

    def test_emulator_mode(self):
        """tests that it runs with emulator driver and resolution provided"""
        config = {"device":"emulator", "mode":"RGB"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == "pygame_input")
        assert(o == {'driver': 'pygame_emulator', 'mode': "RGB"})
        config = {"device":"emulator", "resolution":"400*240", "mode":"RGB"}
        assert(i == "pygame_input")
        assert(o == {'driver': 'pygame_emulator', 'mode': "RGB"})
        # tests for a bug where mode "1" is YAML parsed as integer
        config = {"device":"emulator", "resolution":"400*240", "mode":1}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == "pygame_input")
        assert(o == {'driver': 'pygame_emulator', "mode":"1", 'width': 400, 'height': 240})
        # tests for a bug where mode "1" is YAML parsed as integer
        config = {"device":"emulator", "ui-color":"green"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == "pygame_input")
        assert(o == {'driver': 'pygame_emulator', "mode":"RGB"})
        # tests that the scale parameter is passed
        config = {"device":"emulator", "scale":3}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == "pygame_input")
        assert(o == {'driver': 'pygame_emulator', "scale":3})
        # tests that ui_color results in "mode" set to "RGB" automatically
        config = {"device":"emulator", "ui_color":"green"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == "pygame_input")
        assert(o == {'driver': 'pygame_emulator', "mode":"RGB"})

    def test_beepy(self):
        """tests that beepy config works"""
        config = {"device":"beepy"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == [{'driver': 'pcf8574', 'addr': 63}, {'driver': 'beepy_hid'}])
        assert(o == {'driver': 'beepy_fb', 'fb_num': 1})

    def test_bc_plus_beepykbd(self):
        """tests that ZPUI businesscard QWIIC plus Beepy HID config works"""
        config = {"device":"zpui_bc_v1_qwiic", "input":"beepy_hid"}
        i, o, _ = get_io_configs(config, use_dt=False)
        #print(i, o)
        assert(i == [{'driver': 'pcf8574', 'addr': 63}, 'beepy_hid'])
        assert(o == {'driver': 'sh1106', 'hw': 'i2c'})

    def test_blepis(self):
        """tests that blepis config works"""
        config = {"device":"blepis"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == [{'driver': 'pcf8574', 'addr': 63}, {'driver': 'beepy_hid'}])
        assert(o == {'driver': 'beepy_fb', 'fb_num': 1})

    def test_snowdive(self):
        """tests that snowdive config works"""
        config = {"device":"snowdive"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == [{'driver': 'pcf8574', 'addr': 63}, {'driver': 'beepy_hid', "map_q20":False}])
        assert(o == {'driver': 'beepy_fb', 'fb_num': 1})

    def test_colorberry(self):
        """tests that colorberry config works"""
        config = {"device":"colorberry"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == {'driver': 'beepy_hid'})
        assert(o == {'driver': 'beepy_fb', 'fb_num': 1, "force_color":True})

    def test_nugget(self):
        """tests that nugget config parses"""
        config = {"device":"nugget"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == "nugget_input")
        assert(o == "nugget_output")

    def test_nugget_uart(self):
        """tests that nugget config parses with uart parameter"""
        config = {"device":"nugget", "uart":"/dev/ttyACM0"}
        i, o, _ = get_io_configs(config, use_dt=False)
        assert(i == [{"driver":"nugget_input", "uart":"/dev/ttyACM0"}])
        assert(o == {"driver":"nugget_output", "uart":"/dev/ttyACM0"})

    #io = [{"driver":"beepy_hid"}, {"driver":"beepy_fb", "fb_num":1}]

if __name__ == '__main__':
    unittest.main()
