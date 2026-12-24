
from agent.approval import (
    is_explicit_approval,
    is_explicit_rejection,
    is_high_value_approval,
)


def main():
    assert is_explicit_approval("yes")
    assert is_explicit_approval("confirm order")

    assert is_explicit_rejection("cancel")
    assert is_explicit_rejection("do not place the order")

    assert is_high_value_approval("approve ₹2744", 2744)
    assert not is_high_value_approval("approve ₹2000", 2744)
    assert not is_high_value_approval("yes", 2744)

    print("All approval tests passed!")


if __name__ == "__main__":
    main()
