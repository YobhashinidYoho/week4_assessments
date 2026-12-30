import re

skills_list = ["python", "django", "sql", "git", "excel", "power bi", "statistics", "docker", "java", "html"]

golden = {
    "resume_1": ("Resume of Priya Nair. Skills: Python, Django, PostgreSQL, Git.",
                 ["python", "django", "sql", "git"]),
    "resume_2": ("Resume of Arun Kumar. Built Excel reports and PowerBI dashboards. Daily SQL queries.",
                     ["excel", "power bi", "sql"]),
    "resume_3": ("Resume of Divya Lakshmi. Frontend work with HTML, CSS and JavaScript.",
                     ["html"]),
    "resume_4": ("Resume of Rahul Mehta. Digital marketing and Excellent communication skills.",
                     []),
    "resume_5": ("Resume of Karthik Raja. Docker, Git and Python scripting. MySQL database.",
                     ["docker", "git", "python", "sql"]),
    "resume_6": ("Resume of Vikram Singh. Data analysis with Excel and Statistics. Basic Python.",
                     ["excel", "statistics", "python"]),
    "resume_7": ("Resume of Meena Iyer. REST APIs using Django and Java. Uses SQL Server.",
                     ["django", "java", "sql"]),
    "resume_8": ("Resume of Sneha Rao. Java developer, uses Git daily. Built dashboards in HTML.",
                     ["java", "git", "html"])
}

def old_extract(text):
    found = []
    for s in skills_list:
        if s in text.lower():
            found.append(s)
    return found

def has_skill(skill, text):
    clean = " " + re.sub("[^a-z ]", " ", text.lower()) + " "
    names = [skill]
    if skill == "sql":
        names = ["sql", "postgresql", "mysql"]
    for n in names:
        if " " + n + " " in clean:
            return True
    return False

def new_extract(text):
    found = []
    for s in skills_list:
        if has_skill(s, text):
            found.append(s)
    return found

def evaluate(extract_function):
    tp = fp = fn = exact = 0
    for name, (text, expected) in golden.items():
        found = extract_function(text)
        tp = tp + len([s for s in found if s in expected])
        fp = fp + len([s for s in found if s not in expected])
        fn = fn + len([s for s in expected if s not in found])
        if sorted(found) == sorted(expected):
            exact = exact + 1
        else:
            print("   ", name, "found", found, "expected", expected)
    precision = tp / (tp + fp)
    recall = tp / (tp + fn)
    return precision, recall, exact

def score(found, needed):
    matched = [s for s in needed if s in found]
    return round(len(matched) / len(needed) * 100)

print("BEFORE (old rule) - wrong ones:")
p1, r1, e1 = evaluate(old_extract)
print("Precision", round(p1, 2), "Recall", round(r1, 2), "Exact resumes", e1, "/ 8")

print("\nAFTER (new rule) - wrong ones:")
p2, r2, e2 = evaluate(new_extract)
print("Precision", round(p2, 2), "Recall", round(r2, 2), "Exact resumes", e2, "/ 8")

needed = ["python", "django", "sql", "git"]
total = 0
for name, (text, expected) in golden.items():
    run1 = score(new_extract(text), needed)
    run2 = score(new_extract(text), needed)
    total = total + abs(run1 - run2)
print("\nAverage score difference between 2 runs:", total / 8)