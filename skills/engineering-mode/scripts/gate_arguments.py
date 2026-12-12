"""Keep a controller's distinct inputs from silently replacing one another."""

import argparse


class SingleValue(argparse.Action):
    """Reject a second occurrence even if both values currently resolve to the same object."""

    def __call__(self, parser, namespace, values, option_string=None):
        supplied = vars(namespace).setdefault("_supplied", set())
        if self.dest in supplied:
            repair = "Combine directives in one task file or dispatch separate assignments." if self.dest == "task" else (
                "Supply one value per assignment. Run a separate command for a different subject."
            )
            raise argparse.ArgumentError(
                self, f"NYE-INPUT-001 repeated {option_string} would overwrite an earlier input. "
                      f"{repair} Rerun the command with the corrected arguments."
            )
        supplied.add(self.dest)
        setattr(namespace, self.dest, values)


class GateParser(argparse.ArgumentParser):
    """Leave explicitly repeatable options and arguments forwarded to a worker intact."""

    def add_argument(self, *names, **kwargs):
        if names and names[0].startswith("--") and "action" not in kwargs:
            kwargs["action"] = SingleValue
        return super().add_argument(*names, **kwargs)
