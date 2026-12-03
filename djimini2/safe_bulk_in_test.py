import usb.util
import libusb_package

DJI_VID = 0x070A
DJI_PID = 0x4026

print("Searching for DJI Mini 2...")

dev = libusb_package.find(
    idVendor=DJI_VID,
    idProduct=DJI_PID
)

if dev is None:
    print("DJI Mini 2 not found.")
    raise SystemExit

print(f"DJI device found: VID={dev.idVendor:04X}, PID={dev.idProduct:04X}")

bulk_in = None
target_interface = None

# Find the Bulk IN endpoint automatically
for config in dev:
    for interface in config:
        for endpoint in interface:
            ep_type = usb.util.endpoint_type(endpoint.bmAttributes)
            direction = usb.util.endpoint_direction(endpoint.bEndpointAddress)

            if (
                ep_type == usb.util.ENDPOINT_TYPE_BULK
                and direction == usb.util.ENDPOINT_IN
            ):
                bulk_in = endpoint
                target_interface = interface
                break

        if bulk_in is not None:
            break

    if bulk_in is not None:
        break

if bulk_in is None:
    print("No Bulk IN endpoint found.")
    raise SystemExit

print(f"Interface: {target_interface.bInterfaceNumber}")
print(f"Interface class: 0x{target_interface.bInterfaceClass:02X}")
print(f"Bulk IN endpoint: 0x{bulk_in.bEndpointAddress:02X}")
print(f"Max packet size: {bulk_in.wMaxPacketSize}")

print()
print("Attempting READ-ONLY test...")
print("No data will be written to the device.")

try:
    data = bulk_in.read(
        bulk_in.wMaxPacketSize,
        timeout=1000
    )

    print(f"Received {len(data)} bytes")
    print("Raw bytes:")
    print(bytes(data).hex(" "))

except usb.core.USBTimeoutError:
    print("RESULT: Read timed out.")
    print("No data was available during this test.")

except usb.core.USBError as e:
    print(f"RESULT: USB error: {e}")
    print("Do not change the device driver yet. Save this result.")

except Exception as e:
    print(f"RESULT: Unexpected error: {e}")

print()
print("Test finished. No data was written to the device.")