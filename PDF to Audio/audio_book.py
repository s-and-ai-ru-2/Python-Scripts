"""PDF to Audio Converter.

Failure and absent-result behavior:
- Line 5 (val_converted = int(val)): Calling with non-integer string input raises
  ValueError before reading or speaking.
- Line 11 (for num in range(start_page, page)): When start_page >= page (e.g. requesting
  a page beyond total pages), the loop iterates 0 times and produces no spoken output
  (valid absent-result path of the total contract).
"""
import pyttsx3
import PyPDF2

book = open('python_basics.pdf','rb')
val = input("Enter the page no from where you want to start: ")
val_converted = int(val)
start_page = val_converted-1
pdfReader = PyPDF2.PdfFileReader(book)
page = pdfReader.numPages
print(page)
speaker = pyttsx3.init()
for num in range(start_page,page):
	page = pdfReader.getPage(start_page)
	text = page.extractText()
	speaker.say(text)
	speaker.runAndWait()
