import gauges
import typer
import sys
from prompt_toolkit.application import Application
from prompt_toolkit.key_binding import KeyBindings
from prompt_toolkit.layout import Layout
from prompt_toolkit.layout.containers import Window
from prompt_toolkit.layout.controls import FormattedTextControl

app = typer.Typer()


class GoBackException(Exception):
    """Raised when user presses ESC to go back."""
    pass


def clear_screen() -> None:
    sys.stdout.write("\033[2J\033[H")
    sys.stdout.flush()


def show_and_wait(message: str) -> None:
    clear_screen()
    sys.stdout.write(f"{message}\n\nPress any key to continue...")
    sys.stdout.flush()

    bindings = KeyBindings()

    @bindings.add("<any>")
    def on_key(event) -> None:
        event.app.exit()

    Application(
        layout=Layout(Window(content=FormattedTextControl(""), height=1)),
        key_bindings=bindings,
        full_screen=False,
        erase_when_done=True,
    ).run()
    clear_screen()


def _make_app(control: FormattedTextControl, bindings: KeyBindings, height: int = 1) -> Application:
    return Application(
        layout=Layout(Window(content=control, height=height)),
        key_bindings=bindings,
        full_screen=False,
        erase_when_done=True,
    )


def select_number(prompt_text: str, minimum: int = 0, maximum: int = 10, default: int = 0) -> int:
    value = max(minimum, min(default, maximum))

    def get_text() -> str:
        return f"{prompt_text} {value}  (←→ to change, Enter to confirm, ESC to go back)"

    control = FormattedTextControl(get_text)
    bindings = KeyBindings()

    @bindings.add("left")
    @bindings.add("down")
    def decrement(event) -> None:
        nonlocal value
        if value > minimum:
            value -= 1
            event.app.invalidate()

    @bindings.add("right")
    @bindings.add("up")
    def increment(event) -> None:
        nonlocal value
        if value < maximum:
            value += 1
            event.app.invalidate()

    @bindings.add("enter")
    def accept(event) -> None:
        event.app.exit(result=value)

    @bindings.add("escape")
    @bindings.add("c-c")
    def go_back(event) -> None:
        event.app.exit(result="GO_BACK")

    result = _make_app(control, bindings).run()
    if result == "GO_BACK":
        raise GoBackException()
    return result


def select_choice(prompt_text: str, choices: list) -> str:
    index = 0

    def get_text() -> str:
        lines = [f"{prompt_text}\n"]
        for i, choice in enumerate(choices):
            prefix = " > " if i == index else "   "
            lines.append(f"{prefix}{choice}\n")
        lines.append("\n(↑↓ to move, Enter to confirm, ESC to go back)")
        return "".join(lines)

    control = FormattedTextControl(get_text)
    bindings = KeyBindings()

    @bindings.add("up")
    def prev(event) -> None:
        nonlocal index
        index = (index - 1) % len(choices)
        event.app.invalidate()

    @bindings.add("down")
    def next_choice(event) -> None:
        nonlocal index
        index = (index + 1) % len(choices)
        event.app.invalidate()

    @bindings.add("enter")
    def accept(event) -> None:
        event.app.exit(result=choices[index])

    @bindings.add("escape")
    @bindings.add("c-c")
    def go_back(event) -> None:
        event.app.exit(result="GO_BACK")

    result = _make_app(control, bindings, height=len(choices) + 3).run()
    if result == "GO_BACK":
        raise GoBackException()
    return result


def confirm(prompt_text: str, default: bool = True) -> bool:
    value = default

    def get_text() -> str:
        yn = "Yes" if value else "No"
        return f"{prompt_text} {yn}  (←→ to toggle, Enter to confirm, ESC to go back)"

    control = FormattedTextControl(get_text)
    bindings = KeyBindings()

    @bindings.add("left")
    @bindings.add("right")
    @bindings.add("up")
    @bindings.add("down")
    def toggle(event) -> None:
        nonlocal value
        value = not value
        event.app.invalidate()

    @bindings.add("enter")
    def accept(event) -> None:
        event.app.exit(result=value)

    @bindings.add("escape")
    @bindings.add("c-c")
    def go_back(event) -> None:
        event.app.exit(result="GO_BACK")

    result = _make_app(control, bindings).run()
    if result == "GO_BACK":
        raise GoBackException()
    return result


def select_com_port(minimum: int = 1, maximum: int = 20, default: int = 4) -> str:
    port_number = select_number(
        "Select COM port:",
        minimum=minimum,
        maximum=maximum,
        default=default,
    )
    return f"COM{port_number}"


@app.command()
def run() -> None:
    while True:
        try:
            gauge_type = select_choice(
                "Select the type of gauge:",
                choices=["390", "901P"],
            )

            comport = select_com_port(minimum=1, maximum=20, default=4)

            address = None

            if gauge_type == "390":
                address = select_number("Select physical address:", minimum=0, maximum=10, default=0)

            confirm_message = f"Connect {gauge_type} on {comport}?"
            if address is not None:
                confirm_message = f"Connect {gauge_type} on {comport} with address {address}?"

            if not confirm(confirm_message, default=True):
                continue

            break
        except GoBackException:
            continue

    if gauge_type == "390":
        gauge = gauges.Gauge390(port=comport, address=address, physical_address=address)
    else:
        gauge = gauges.Gauge901(port=comport, address=address)

    gauge.connect_gauge()
    show_and_wait(f"Connected to {gauge_type} on {comport}")
    while True:
        choices = ["Read Pressure", "Get Address", "Set Address", "Set Unit", "Disconnect and Exit"]

        try:
            action = select_choice("Select an action:", choices=choices)
        except GoBackException:
            gauge.disconnect_gauge()
            clear_screen()
            return run()

        if action == "Read Pressure":
            result = gauge.read_pressure()
            show_and_wait(f"Pressure: {result}")
        elif action == "Get Address":
            result = gauge.get_address()
            show_and_wait(f"Gauge address: {result}")
        elif action == "Set Address":
            try:
                new_address = select_number("Select new physical address:", minimum=0, maximum=10, default=0)
                result = gauge.set_address(new_address)
                show_and_wait(f"New gauge address: {gauge.get_address()}")
            except GoBackException:
                continue
        elif action == "Set Unit":
            if not isinstance(gauge, gauges.Gauge901):
                show_and_wait("Set Unit is only supported on 901P gauges.")
                continue
            try:
                unit = select_choice("Select new unit:", choices=["Torr", "MBar", "Pascal"])
                result = gauge.set_unit(unit)
                show_and_wait(f"New unit: {result}")
            except GoBackException:
                continue
        elif action == "Disconnect and Exit":
            gauge.disconnect_gauge()
            clear_screen()
            return run()

if __name__ == "__main__":
    app()
