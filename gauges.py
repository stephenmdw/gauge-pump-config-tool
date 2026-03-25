import serial

class Gauge:
    def __init__(self, port='COM4', baudrate=9600, parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE, bytesize=serial.EIGHTBITS, timeout=1, address=None):
        self.ser = serial.Serial(
            port=port,
            baudrate=9600,
            parity=serial.PARITY_NONE,
            stopbits=serial.STOPBITS_ONE,
            bytesize=serial.EIGHTBITS,
            timeout=1,
        )
        self.address = address
        if address is None:
            self.address = self.get_address()

    def connect_gauge(self):
        if self.ser.is_open:
            print("Gauge is connected")
        else:
            try:
                self.ser.open()
            except:
                raise Exception("Failed to connect to gauge")

    def disconnect_gauge(self):
        if self.ser.is_open:
            self.ser.close()
        else:
            print("Gauge is already disconnected")

    def read_pressure(self):
        if self.ser.is_open:
            self.ser.write(b'@254PR3?;FF')
            response = self.ser.read(20)
            try:
                return response.decode().split('ACK')[1].split(';FF')[0]
            except (IndexError, UnicodeDecodeError):
                raise Exception(f"Unexpected pressure response: {response!r}")

    def get_address(self):
        self.ser.write(b'@254AD?;FF')
        response = self.ser.read(20)
        if response.startswith(b'@') and len(response) >= 4:
            self.address = int(response[1:4])
            return self.address
        raise Exception(f"Unexpected address response: {response!r}")


class Gauge390(Gauge):
    def __init__(self, port='COM4', baudrate=9600, parity=serial.PARITY_NONE, stopbits=serial.STOPBITS_ONE, bytesize=serial.EIGHTBITS, timeout=1, address=None, physical_address=0):
        super().__init__(port, baudrate, parity, stopbits, bytesize, timeout, address)
        self.physical_address = physical_address

    def unlock_gauge(self):
        try:
            self.ser.write(f'#{self.physical_address:02d}UNL\n\r'.encode())
            return self.ser.read(20)
        except:
            raise Exception("Failed to unlock gauge")

    def set_address(self, new_address):
        if not (0 <= new_address <= 254):
            raise ValueError("Address must be between 0 and 254")
        self.unlock_gauge()
        command = f'@{self.address:03d}AD!{new_address:03d};FF'.encode()
        self.ser.write(command)
        response = self.ser.read(20)
        if response.startswith(b'@') and len(response) >= 4:
            self.address = int(response[1:4])
            return self.address
        raise Exception(f"Unexpected set address response: {response!r}")


class Gauge901(Gauge):
    def unlock_gauge(self):
        try:
            self.ser.write(f'@{self.address:03d}FD!UNLOCK;FF'.encode())
            return self.ser.read(20)
        except:
            raise Exception("Failed to unlock gauge")

    def set_address(self, new_address):
        if not (0 <= new_address <= 254):
            raise ValueError("Address must be between 0 and 254")
        self.unlock_gauge()
        command = f'@{self.address:03d}AD!{new_address:03d};FF'.encode()
        self.ser.write(command)
        response = self.ser.read(20)
        if response.startswith(b'@') and len(response) >= 4:
            self.address = int(response[1:4])
            return self.address
        raise Exception(f"Unexpected set address response: {response!r}")

    def set_unit(self, unit):
        command = f'@{self.address:03d}U!{unit};FF'.encode()
        self.ser.write(command)
        response = self.ser.read(20)
        if not response:
            raise Exception("No response from gauge when setting unit")
        return response
