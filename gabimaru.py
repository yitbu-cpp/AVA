students={}
def top_student(students):
    highest_mark=students[names[0]]
    highest_name=names[0]
    lowest_mark=students[names[0]]
    lowest_name=names[0]
    for key,value in students.items():
        if value > highest_mark:
            highest_mark= value
            highest_name= key
        elif value < lowest_mark:
            lowest_mark= value
            lowest_name= key
    return highest_name,lowest_name
print(f"the top and the bottom students are {top_student(students)} respectivliy")
while True:
    name=(input("enter student name:")).strip()
    if not name:
        break
    mark=int(input("enter student mark:"))
    students[name]=mark
    names=list(students)
print(students)#Empty dict check. Put the "if the dict is empty, return" check at the top of the function, before you touch names[0]. What should it return when there are two results? Think about it, since your function returns a pair.
#int(input(...)) has no try/except. Typing abc for a mark crashes the program. Wrap it so a bad mark asks again, and use continue so it re-asks the mark, not the name.
#Output. The function returns a pair, so printing it shows ('Ali', 'Zed') with brackets and quotes. Unpack it into two variables when you call it, and then print each one in the f-string. Also, respectivliy is missing a space before it and is misspelled.
#Structure. Define the function before the code that calls it. It happens to work here since the call comes after the def, but putting functions at the top is the habit to build.



