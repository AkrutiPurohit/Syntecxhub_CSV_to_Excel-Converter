import csv
import os
from tabulate import tabulate

csv_filename = "students_database.csv"
file_exists = os.path.isfile(csv_filename)

class Student:
  def __init__(self,id,name,grade):
    self.id = id
    self.name = name
    self.grade = grade
  def to_csv_row(self):
        return [self.id, self.name, self.grade]

class Manager:
  def __init__(self, filename="students_database.csv"):
        self.csv_filename = filename
        self.existing_ids = set()
        
        # Check if the file already exists
        if os.path.isfile(self.csv_filename):
            # It exists! Let's read it to grab the existing IDs
            with open(self.csv_filename, mode='r', encoding='utf-8') as file:
                csv_reader = csv.reader(file)
                next(csv_reader, None)  # Skip header
                for row in csv_reader:
                    if row:
                        self.existing_ids.add(int(row[0]))
        else:
            # It does NOT exist! Let's create it and write headers right now
            with open(self.csv_filename, mode='w', newline='', encoding='utf-8') as file:
                writer = csv.writer(file)
                writer.writerow(["Student ID", "Name", "Grade"])
  
  def generate_next_id(self):
    if not self.existing_ids:
        return 1
    return max(self.existing_ids) + 1
  
  def list_stud(self):
    if not os.path.isfile(self.csv_filename):
        print("No student records found.")
        return

    with open(self.csv_filename, mode='r', encoding='utf-8') as file:
        csv_reader = csv.reader(file)
        
        header = next(csv_reader, None)
        data_rows = [row for row in csv_reader if row]
        
        print("\n" + tabulate(data_rows, headers=header, tablefmt="grid") + "\n")
  
  def add_stud(self,name,grade):
    new_id = self.generate_next_id()
    new_stud = Student(new_id,name,grade)
    with open(self.csv_filename, mode='a', newline='', encoding='utf-8') as file:
      writer = csv.writer(file)
      writer.writerow(new_stud.to_csv_row())
    # Remember to keep the id tracking synced in memory
    self.existing_ids.add(new_id)
  
  def update_stud(self, target_id):
    temp_filename = "temp_students.csv"
    student_found = False

    with open(self.csv_filename, mode='r', encoding='utf-8') as read_file, \
         open(temp_filename, mode='w', newline='', encoding='utf-8') as write_file:
         
        csv_reader = csv.reader(read_file)
        csv_writer = csv.writer(write_file)

        header = next(csv_reader, None)
        if header:
            csv_writer.writerow(header)

        for row in csv_reader:
            if int(row[0]) == target_id:
                student_found = True
                print(f"Current Data: Name: {row[1]}, Grade: {row[2]}")
                
                # Validation loop inside update for clean inputs
                while True:
                    new_name = input("Enter new name: ")
                    if new_name.replace(" ", "").isalpha():
                        break
                    print("\n[ERROR] Enter proper input! Name must contain only alphabets.")
                    print("-> Example of proper input: Akruti or John Doe\n")
                    cont = input("Do you want to continue the program? (y/n): ").strip().lower()
                    if cont != 'y' and cont != 'yes':
                        print("Exiting...")
                        exit()
                
                while True:
                    try:
                        new_grade = int(input("Enter new grade: "))
                        break
                    except ValueError:
                        print("\n[ERROR] Enter proper input! Grade must be an integer value.")
                        print("-> Example of proper input: 8 or 10 or 12\n")
                        cont = input("Do you want to continue the program? (y/n): ").strip().lower()
                        if cont != 'y' and cont != 'yes':
                            print("Exiting...")
                            exit()
                
                updated_stud = Student(target_id, new_name, new_grade)
                csv_writer.writerow(updated_stud.to_csv_row())
            else:
                csv_writer.writerow(row)

    os.remove(self.csv_filename)
    os.rename(temp_filename, self.csv_filename)

    if student_found:
        print("Student updated successfully!!")
    else:
        print("Student ID not found.")

  def delete_stud(self, target_id):
    temp_filename = "temp_students.csv"
    student_found = False

    with open(self.csv_filename, mode='r', encoding='utf-8') as read_file, \
         open(temp_filename, mode='w', newline='', encoding='utf-8') as write_file:
         
        csv_reader = csv.reader(read_file)
        csv_writer = csv.writer(write_file)

        header = next(csv_reader, None)
        if header:
            csv_writer.writerow(header)

        for row in csv_reader:
            if int(row[0]) == target_id:
                student_found = True
                continue
            
            csv_writer.writerow(row)

    os.remove(self.csv_filename)
    os.rename(temp_filename, self.csv_filename)

    if student_found:
        print("Student deleted successfully!!")
    else:
        print("Student ID not found.")
        

def driver(o):
  m1 = Manager()
   
  if o == 1:
    name = input("Enter student's name: ")
    # Check if name contains only alphabets (allowing spaces)
    if not name.replace(" ", "").isalpha():
        print("\n[ERROR] Enter proper input! Name must contain only alphabets.")
        print("-> Example of proper input: Akruti or John Doe\n")
        cont = input("Do you want to continue the program? (y/n): ").strip().lower()
        if cont == 'y' or cont == 'yes':
            return # Drops out of option 1 entirely, loops back to menu
        else:
            print("Exiting...")
            exit()

    # Protect Grade input against crashes
    try:
        grade = int(input("Enter student's grade: "))
    except ValueError:
        print("\n[ERROR] Enter proper input! Grade must be an integer value.")
        print("-> Example of proper input: 8 or 10 or 12\n")
        cont = input("Do you want to continue the program? (y/n): ").strip().lower()
        if cont == 'y' or cont == 'yes':
            return # Discards the name entered above, goes back to clean menu
        else:
            print("Exiting...")
            exit()
    
    m1.add_stud(name, grade)
    print("Student added successfully!!")

  elif o == 2:
    try:
        id_to_update = int(input("Enter student's ID to update: "))
        m1.update_stud(id_to_update)
    except ValueError:
        print("\n[ERROR] Enter proper input! ID must be an integer value.")
        print("-> Example of proper input: 1 or 2 or 15\n")
        cont = input("Do you want to continue the program? (y/n): ").strip().lower()
        if cont != 'y' and cont != 'yes':
            print("Exiting...")
            exit()

  elif o == 3:
    try:
        id_to_delete = int(input("Enter student's ID to delete: "))
        m1.delete_stud(id_to_delete)
    except ValueError:
        print("\n[ERROR] Enter proper input! ID must be an integer value.")
        print("-> Example of proper input: 1 or 2 or 15\n")
        cont = input("Do you want to continue the program? (y/n): ").strip().lower()
        if cont != 'y' and cont != 'yes':
            print("Exiting...")
            exit()

  elif o == 4:
    m1.list_stud()

  elif o == 5:
    print("Exiting...")

  else:
    print("Enter valid option!!!")
  
def main():
    option = 0
    while option != 5:
        try:
            option = int(input(f"1.Add Student\n2.Update Student\n3.Delete Student\n4.List Students\n5.Exit\nEnter your chooise: "))
            driver(option)
        except ValueError:
            print("\n[ERROR] Enter proper input! Option must be an integer selection.")
            print("-> Example of proper input: 1 or 4 or 5\n")
            cont = input("Do you want to continue the program? (y/n): ").strip().lower()
            if cont == 'y' or cont == 'yes':
                option = 0 # Reset option so loop continues cleanly
            else:
                print("Exiting...")
                exit()

if __name__ == "__main__":
    main()
