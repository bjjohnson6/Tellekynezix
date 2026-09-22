class DroneInterface:
    """These are some common actions that our drone should be able to support."""

    def connect(self):
        raise NotImplementedError

    def takeoff(self):
        raise NotImplementedError
    
    def land (self):
        raise NotImplementedError

    
class IndoorDrone(DroneInterface):

        def __init__(self, tello):
            self.tello = tello

        def connect(self):
            self.tello.connect(wait_for_state=False)
            return self.tello.get_battery()

        def takeoff(self):
            self.tello.takeoff()

        def land(self):
            self.tello.land()

class OutdoorDrone(DroneInterface):
        def connect(self):
            print("Outdoor drone: connect requested")

        def takeoff(self):
            print("Outdoor drone: takeoff requested")
        
        def land(self):
            print("Outdoor drone: land requested")


#if __name__ == "__main__":
#    outdoor_drone = OutdoorDrone()

#    outdoor_drone.connect()
#    outdoor_drone.takeoff()
#   outdoor_drone.land()


