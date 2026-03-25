import serial

ser = serial.Serial(
            port = 'COM4',
            baudrate = 9600,
            timeout = 1)


ser.write(f'@{ser.address:03d}FD!UNLOCK;FF'.encode())
ser.read_all()
