from turtle import *
import random
speed(-1)
width(3)
colors = ['sky blue', 'navy', "steel blue", 'cyan']

# Complexity: O(N) operations where N = (stop - start) // step = 102 iterations for range(0, 204, 2).
# Each iteration performs 1 random.shuffle and 2 turtle drawing operations (color, circle), yielding 3N total operations.
# Space complexity: O(1) auxiliary space (colors list mutated in-place).
def main():
    for i in range(0, 204, 2):
        random.shuffle(colors)
        color(colors[0])
        circle(10+i, 100, 2)

if __name__ == '__main__':
    ht()
    main()
    mainloop()
