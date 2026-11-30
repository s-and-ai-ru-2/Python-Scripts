import math

def from_cel():
    """Convert a Celsius temperature to Fahrenheit or Kelvin.

    Takes no arguments and returns None. It reads two lines from stdin: the
    temperature (anything float() accepts) and a choice, then prints one line.
    The only choice that selects Fahrenheit is the exact text 'a'; every other
    input (including 'b') falls through to Kelvin. Nothing is validated, so
    values below absolute zero are converted without complaint.

    Worked example, ordinary input. x = 25.0, y = 'a':
    25.0 * (9/5) = 45.0, then + 32 = 77.0.

        Input:  25, then a
        Output: The temperature is: 77.0 °F

    Worked example, smallest valid input (absolute zero, -273.15 C). x = -273.15,
    y = 'a': -273.15 * (9/5) = -491.67, then + 32 = -459.67. The printed value
    is -459.66999999999996 because of binary floating point:

        Input:  -273.15, then a
        Output: The temperature is: -459.66999999999996 °F

    Decisive step: the `if y == 'a'` test chooses the formula. Kelvin is just
    x + 273.15, so the same input with 'b' prints 0.0 K.
    """
    x = float(input("Enter Temperature: "))
    y = input("You want to convert it into: \n (a)fahrenheit (b)Kelvin ")
    
    if y == 'a':
        final = (x*(9/5)) + 32
        print(f"The temperature is: {final} °F")

    else:
        final = x + 273.15
        print(f"The temperature is: {final} K")

        

def from_fah():
    x = float(input("Enter Temperature: "))
    y = input("You want to convert it into: \n (a)celsius (b)Kelvin ")
    
    if y == 'a':
        final = (x - 32)*(5/9)
        print(f"The temperature is: {final} °C")


    else:
        final = (x - 32)*(5/9) + 273.15
        print(f"The temperature is: {final} K")


def from_Kel():
    x = float(input("Enter Temperature: "))
    y = input("You want to convert it into: \n (a)celsius (b)fahrenheit ")
    
    if y == 'a':
        final = x - 273.15
        print(f"The temperature is: {final} °C")

    else:
        final = (x - 273.15)*(5/9) + 32
        print(f"The temperature is: {final} °F")




def get_temp():
    global t
    t = input("What would you like to convert from? (input no.): \n (1)Celsius (2)fahrenheit (3)Kelvin ")

get_temp()


if t == "1":
    from_cel()

elif t == '2':
    from_fah()

elif t == '3':
    from_Kel()

else:
    print("please enter a correct input")
    get_temp()
