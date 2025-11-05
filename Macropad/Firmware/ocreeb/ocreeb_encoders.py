# ocreeb_encoders.py
from adafruit_seesaw import rotaryio, digitalio
from kmk.modules.encoder import BaseEncoder

class OcreebEncoder(BaseEncoder):
    def __init__(self, seesaw, button_pin, encoder_idx=0, is_inverted=False):
        super(OcreebEncoder, self).__init__(is_inverted)
        self.seesaw = seesaw
        self.encoder = rotaryio.IncrementalEncoder(self.seesaw, encoder_idx)
        self.button_pin = button_pin

        if self.button_pin is not None:
            self.seesaw.pin_mode(button_pin, self.seesaw.INPUT_PULLUP)
            self.switch = digitalio.DigitalIO(self.seesaw, button_pin)

        self._state = self.encoder.position

    def update_state(self):
        # Rotation events
        new_state = self.encoder.position
        if new_state != self._state:
            if new_state > self._state:
                self._direction = 1
            else:
                self._direction = -1
            self._state = new_state
            self.on_move_do(self.get_state()) # XXX this get_state will return old button state, is it ok?

        # Velocity
        # XXX Does the delay of i2c comms mess velocity computation?
        self.velocity_event()

        # Button events
        if self.button_pin is not None:
            self.button_event()

    def button_event(self):
        sw_value = self.switch.value
        if not sw_value and not self._button_held:
            # Pressed
            self._button_held = True
            if self.on_button_do is not None:
                self.on_button_do(self.get_state())

        if sw_value and self._button_held:
            # Released
            self._button_held = False

    def get_state(self):
        return {
            'direction': -self._direction if self.is_inverted else self._direction,
            'position': self._state,
            'is_pressed': self._button_held,
            'velocity': self._velocity,
        }

class OcreebEncoders:
    def __init__(self, seesaw, num_encoders, enc_buttons, keyboard, on_move_callback, on_button_callback):
        self.encoders = []
        self.seesaw = seesaw
        self.buttons_mask = self.gpio_mask(enc_buttons) if enc_buttons else None

        for idx in range(num_encoders):
            button_pin = enc_buttons[idx] if idx < len(enc_buttons) else None
            new_encoder = OcreebEncoder(
                seesaw,
                button_pin,
                encoder_idx=idx
            )
            new_encoder.on_move_do = lambda x, bound_idx=idx: on_move_callback(keyboard, bound_idx, x)
            new_encoder.on_button_do = lambda x, bound_idx=idx: on_button_callback(keyboard, bound_idx, x) if button_pin else None

            self.encoders.append(new_encoder)

        self.set_interrupts(num_encoders)

    def set_interrupts(self, num_encoders):
        if self.buttons_mask:
            self.seesaw.pin_mode_bulk(self.buttons_mask, self.seesaw.INPUT_PULLUP)
            self.seesaw.set_GPIO_interrupts(self.buttons_mask, True)

        for idx in range(num_encoders):
            self.seesaw.enable_encoder_interrupt(idx)

    def update_encoders(self):
        for encoder in self.encoders:
            encoder.update_state()

    def gpio_mask(self, pins):
        mask = 0
        for pin in pins:
            mask |= 1 << pin
        return mask
