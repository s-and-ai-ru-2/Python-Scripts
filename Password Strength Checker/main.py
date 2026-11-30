from model.model import predict   # import model

def main():
    """Prompt for a password, classify its strength, and print the result.

    State flow from input to result:
    1. ``password_to_test`` reads the raw ``str`` returned by ``input(...)``.
    2. Decisive transition: ``predicted_class = int(predict(password_to_test))``
       coerces the model's prediction (``0`` weak, ``1`` moderate, ``2`` strong)
       to an integer label, which determines the displayed classification.
    3. Prints ``"Password strength classification: <predicted_class> / 2"``
       and returns ``None``.

    Worked examples (smallest valid input ``""`` and ordinary input ``"P@ssw0rd!9"``):

    >>> import main
    >>> from unittest.mock import patch
    >>> with patch("builtins.input", return_value=""), patch.object(main, "predict", return_value=0):
    ...     main.main()
    Password strength classification: 0 / 2
    >>> with patch("builtins.input", return_value="P@ssw0rd!9"), patch.object(main, "predict", return_value=2):
    ...     main.main()
    Password strength classification: 2 / 2
    """
    password_to_test = input("Enter a password to check its strength: ")   # get password from terminal
    predicted_class = int(predict(password_to_test))   # evaluate password strength
    print(f"Password strength classification: {predicted_class} / 2")   # output 0 - weak, 1 - moderate, or 2 - strong

if __name__ == "__main__":  main()