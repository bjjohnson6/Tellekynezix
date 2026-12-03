import libusb_package
import usb.util

dev = libusb_package.find(idVendor=0x070A, idProduct=0x4026)

if dev is None:
    print("DJI device not found")
else:
    print("DJI device found")
    print(f"VID: {hex(dev.idVendor)}")
    print(f"PID: {hex(dev.idProduct)}")

    for cfg in dev:
        print(f"\nConfiguration: {cfg.bConfigurationValue}")

        for intf in cfg:
            print(
                f"Interface: {intf.bInterfaceNumber}, "
                f"Alt Setting: {intf.bAlternateSetting}, "
                f"Class: {hex(intf.bInterfaceClass)}"
            )

            for ep in intf:
                direction = (
                    "IN"
                    if usb.util.endpoint_direction(ep.bEndpointAddress)
                    == usb.util.ENDPOINT_IN
                    else "OUT"
                )

                ep_type = usb.util.endpoint_type(ep.bmAttributes)

                if ep_type == usb.util.ENDPOINT_TYPE_BULK:
                    type_name = "BULK"
                elif ep_type == usb.util.ENDPOINT_TYPE_INTERRUPT:
                    type_name = "INTERRUPT"
                elif ep_type == usb.util.ENDPOINT_TYPE_ISO:
                    type_name = "ISOCHRONOUS"
                else:
                    type_name = "CONTROL"

                print(
                    f"  Endpoint: {hex(ep.bEndpointAddress)} | "
                    f"Direction: {direction} | "
                    f"Type: {type_name} | "
                    f"Max Packet Size: {ep.wMaxPacketSize}"
                )