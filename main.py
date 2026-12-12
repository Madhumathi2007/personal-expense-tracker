FILE = "expenses.txt"


def welcome():
    print ("Personal Expenses Tracker")
    print ("-------------------------")
    print ("1. Add Expenses")
    print ("2. View Expenses")
    print ("3. Total Expenses")
    print ("4. Remove Expenses")
    print ("5. Exit")
    print ("-------------------------")


def load_expenses():
    expenses = []
    try:
        with open(FILE, "r") as f:
            for line in f:
                if not line.strip():
                    continue
                category, amount = line.strip().split(",", 1)
                expenses.append({"category": category, "amount": float(amount)})
    except FileNotFoundError:
        print("File doesn't exist yet. A new one will be created when you save an expense.")
    except Exception as e:
        print(f"Error loading expenses: {e}")
    return expenses


def save_expenses(expenses):
    with open(FILE, "w") as f:
        for e in expenses:
            f.write(f"{e['category']},{e['amount']}\n")


def add_expense(expenses):
    try:
        category = input("Enter your category: ").replace(",", " ").strip()
        amount = float(input("Enter your amount: "))
        expenses.append({"category": category, "amount": amount})
        save_expenses(expenses)
        print("Expense added.")
    except ValueError:
        print("Invalid amount input.")
    except Exception as e:
        print(e)


def view_expense(expenses):
    if not expenses:
        print("\nThere are no expenses to view.")
        return

    print("\nExpenses:")
    for i, e in enumerate(expenses, start=1):
        print(f"{i}. {e['category']} = ${e['amount']:.2f}")
    print()


def total_expense(expenses):
    total = sum(e["amount"] for e in expenses)
    print(f"Your Total Expenditure is: ${total:.2f}")


def remove_expense(expenses):
    if not expenses:
        print("\nThere are no expenses to remove.")
        return

    view_expense(expenses)
    try:
        number = int(input("Enter your number: "))
        if 1 <= number <= len(expenses):
            removed = expenses.pop(number - 1)
            save_expenses(expenses)
            print(f"Removed: {removed['category']} - ${removed['amount']:.2f}")
        else:
            print("Invalid Number\n")
    except ValueError:
        print("Enter a valid number.\n")


def main():
    welcome()
    expenses = load_expenses()
    while True:
        choice = input("Choose: ").strip()
        if choice == "1":
            add_expense(expenses)
        elif choice == "2":
            view_expense(expenses)
        elif choice == "3":
            total_expense(expenses)
        elif choice == "4":
            remove_expense(expenses)
        elif choice == "5":
            print("Thank you for using our program!")
            return
        else:
            print("Invalid Input")


if __name__ == "__main__":
    main()