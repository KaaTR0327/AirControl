class AudioUnavailable(RuntimeError):
    """Windows does not have an accessible default audio endpoint."""


class VolumeController:
    def perform(self, name: str):
        try:
            from pycaw.pycaw import AudioUtilities

            endpoint = AudioUtilities.GetSpeakers().EndpointVolume
            if name == "mute":
                endpoint.SetMute(int(not endpoint.GetMute()), None)
            else:
                step = 0.04 if name == "volume_up" else -0.04
                level = max(0, min(1, endpoint.GetMasterVolumeLevelScalar() + step))
                endpoint.SetMasterVolumeLevelScalar(level, None)
        except Exception as error:
            raise AudioUnavailable("Select an audio output and check Windows Audio service.") from error
