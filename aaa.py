class StudentManager:
    def __init__(self):
        self.students = []

    def add_student(self, name, score):
        if name != "" and score >= 0 and score <= 100:
            self.students.append([name, score])
            print(name + " added")  # 问题：业务逻辑直接print
        else:
            print("invalid input")

    def get_average(self):
        total = 0

        for student in self.students:
            total += student[1]

        return total / len(self.students)  # 问题：可能除0

    def find_student(self, name):
        for i in range(len(self.students)):  # 问题：不Pythonic
            if self.students[i][0] == name:
                return self.students[i]

        return None

    def update_score(self, name, new_score):
        found = False

        for student in self.students:
            if student[0] == name:
                student[1] = new_score
                found = True

        if found == True:  # 问题：冗余写法
            print("updated")
        else:
            print("student not found")

    def print_students(self):
        for student in self.students:
            print("Name: " + student[0] + ", Score: " + str(student[1]))

    def remove_student(self, name):
        for student in self.students:
            if student[0] == name:
                self.students.remove(student)  # 问题：遍历时修改列表
                print("removed")


manager = StudentManager()

manager.add_student("Alice", 90)
manager.add_student("Bob", 80)
manager.add_student("", 50)

manager.print_students()

print("Average:", manager.get_average())

manager.update_score("Alice", 95)

manager.remove_student("Bob")

manager.print_students()