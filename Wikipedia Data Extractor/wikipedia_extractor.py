import wikipedia

# Print the requested topic first, then select the language for the fixed
# Open Source lookup. Both summary strings are printed unchanged.
search=input("Enter the topic you want: ")
print(wikipedia.summary(search))

language = "jp"
wikipedia.set_lang(language)

print(f"Summary of Open source in {language}:", wikipedia.page("Open Source").summary)