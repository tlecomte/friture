from unittest.mock import Mock, patch

from friture.audiobackend import __AudioBackend as Backend


def test_undecodable_device_name():
    devices = {
        1: dict(index=1, hostapi=0, name="Mic", max_input_channels=1, max_output_channels=0),
        2: dict(index=2, hostapi=1, name="Headset", max_input_channels=1, max_output_channels=2),
    }
    apis = (dict(name="A", devices=[0, 1]), dict(name="B", devices=[2]))

    def query_devices(device=None):
        if device is None or device == 0:
            raise UnicodeDecodeError("utf-8", b"\xc2 ", 0, 1, "invalid continuation byte")
        return devices[device]

    with patch("friture.audiobackend.sounddevice") as sd, \
            patch.object(Backend, "open_stream", return_value=(Mock(), None, None, 1)) as open_stream:
        sd.query_devices.side_effect = query_devices
        sd.query_hostapis.side_effect = lambda index=None: apis if index is None else apis[index]
        sd.default.device = (2, 0)

        backend = Backend()

        # Keep PortAudio IDs, even though device 0 (the output default) was skipped.
        assert [d["index"] for d in backend.input_devices] == [2, 1]
        assert [d["index"] for d in backend.output_devices] == [2]
        open_stream.assert_called_once_with(devices[2])
        inputs = backend.get_readable_devices_list()
        assert "Headset" in inputs[0] and "(default)" in inputs[0]
        assert "Mic" in inputs[1] and "(default)" not in inputs[1]
        outputs = backend.get_readable_output_devices_list()
        assert "Headset" in outputs[0] and "(default)" not in outputs[0]
