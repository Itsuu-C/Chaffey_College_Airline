from decimal import Decimal, InvalidOperation, ROUND_HALF_UP

# Configuration

SALES_TAX_RATE = Decimal("0.09")
CHILD_OR_SENIOR_DISCOUNT = Decimal("0.20")
FIRST_CLASS_FARE = Decimal("500.00")
COACH_FARE = Decimal("199.00")

# Seat inventory stored by cabin, with each seat mapped to its reservation ID.
seats = {
    "first": {f"{row}{letter}": None
              for row in range(4) for letter in "AB"},
    "coach": {f"{row}{letter}": None
              for row in range(10) for letter in "ABCD"},
}

# Reservations keyed by a unique reservation ID.
reservations = {}
next_reservation_id = 1001

# Display UI

def user_interface():
    print("\n" + "=" * 65)
    print("                 WELCOME TO CHAFFEY AIRLINES")
    print("=" * 65)
    print("1. Make a reservation")
    print("2. Change a reservation")
    print("3. View seating")
    print("4. View reservations")
    print("5. Quit")
    print("=" * 65)


def print_seat_map():
    """Display seat availability for each cabin."""
    for cabin, cabin_seats in seats.items():
        print(f"\n{cabin.title()} Class")
        print("-" * 40)
        for seat, reservation_id in cabin_seats.items():
            status = "Available" if reservation_id is None else "Occupied"
            print(f"{seat}: {status:<10}", end="\t")
            if seat.endswith(("B", "D")):
                print()
        print()


def print_reservations():
    """Display all current reservations without exposing payment information."""
    if not reservations:
        print("\nThere are currently no reservations.")
        return

    print("\nCurrent Reservations")
    print("-" * 65)
    for reservation_id, details in reservations.items():
        print(
            f"ID: {reservation_id} | Name: {details['name']} | "
            f"Class: {details['class'].title()} | Seat: {details['seat']} | "
            f"Fare: ${details['price']:.2f}"
        )

# Input prompts

def get_age():
    """Prompt until a valid, non-negative age is entered."""
    while True:
        try:
            age = int(input("Enter passenger age: ").strip())
            if age < 0 or age > 120:
                print("Please enter an age between 0 and 120.")
                continue
            return age
        except ValueError:
            print("Invalid age. Please enter a whole number.")


def get_payment_amount():
    """Prompt until a valid, non-negative payment amount is entered."""
    while True:
        try:
            amount = Decimal(input("Enter payment amount ($): ").strip())
            if not amount.is_finite() or amount < 0:
                print("Enter a valid, non-negative amount.")
                continue
            return amount.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)
        except InvalidOperation:
            print("Invalid amount. Example: 250.00")


def get_available_seat(cabin):
    """Return a valid available seat, or None if the cabin is full."""
    available = [seat for seat, reservation_id in seats[cabin].items()
                 if reservation_id is None]

    if not available:
        print(f"No seats are currently available in {cabin.title()} Class.")
        return None

    print("Available seats: " + ", ".join(available))
    while True:
        seat_choice = input("Choose a seat: ").strip().upper()
        if seat_choice not in seats[cabin]:
            print("That seat does not exist in this cabin.")
        elif seats[cabin][seat_choice] is not None:
            print("That seat is occupied. Please choose another.")
        else:
            return seat_choice


# Business logic

def calculate_price(cabin, age):
    """Calculate the fare after tax and any age-based discount."""
    if cabin not in ("first", "coach"):
        raise ValueError("Cabin must be 'first' or 'coach'.")
    if not isinstance(age, int) or age < 0:
        raise ValueError("Age must be a non-negative integer.")

    base_fare = FIRST_CLASS_FARE if cabin == "first" else COACH_FARE
    discount = CHILD_OR_SENIOR_DISCOUNT if age < 7 or age > 65 else Decimal("0")
    total = base_fare * (Decimal("1") + SALES_TAX_RATE)
    total *= Decimal("1") - discount
    return total.quantize(Decimal("0.01"), rounding=ROUND_HALF_UP)


def process_payment(total_price):
    """Collect payment and return True only when the full fare is paid."""
    print(f"Total ticket price: ${total_price:.2f}")
    amount_paid = get_payment_amount()

    if amount_paid < total_price:
        print(f"Insufficient funds. You are ${total_price - amount_paid:.2f} short.")
        return False

    change = amount_paid - total_price
    print("Payment successful.")
    if change:
        print(f"Change due: ${change:.2f}")
    return True


def make_reservation():
    """Create a reservation after validating the passenger and seat details."""
    global next_reservation_id

    print("\n--- Make a Reservation ---")
    cabin = input("Choose class (first/coach): ").strip().lower()
    if cabin not in seats:
        print("Invalid class. Please choose first or coach.")
        return

    name = input("Enter passenger name: ").strip()
    if not name:
        print("Passenger name cannot be blank.")
        return

    age = get_age()
    seat_choice = get_available_seat(cabin)
    if seat_choice is None:
        return

    total_price = calculate_price(cabin, age)
    if not process_payment(total_price):
        print("Reservation was not created.")
        return

    reservation_id = next_reservation_id
    next_reservation_id += 1

    reservations[reservation_id] = {
        "name": name,
        "age": age,
        "class": cabin,
        "seat": seat_choice,
        "price": total_price,
    }
    seats[cabin][seat_choice] = reservation_id

    print(
        f"\nReservation confirmed! ID: {reservation_id} | "
        f"Passenger: {name} | Seat: {seat_choice} | "
        f"Class: {cabin.title()} | Total: ${total_price:.2f}"
    )


def change_reservation():
    """Move a passenger to an available seat without losing the original booking."""
    print("\n--- Change a Reservation ---")
    try:
        reservation_id = int(input("Enter reservation ID: ").strip())
    except ValueError:
        print("Reservation ID must be a number.")
        return

    if reservation_id not in reservations:
        print("Reservation not found.")
        return

    reservation = reservations[reservation_id]
    old_cabin = reservation["class"]
    old_seat = reservation["seat"]

    print(
        f"Current booking: {reservation['name']} — "
        f"{old_cabin.title()} Class, seat {old_seat}"
    )
    new_cabin = input("Choose new class (first/coach): ").strip().lower()
    if new_cabin not in seats:
        print("Invalid class. The original reservation was not changed.")
        return

    # The current seat is treated as available when rebooking within the same cabin
    available = [
        seat for seat, assigned_id in seats[new_cabin].items()
        if assigned_id is None or
        (new_cabin == old_cabin and seat == old_seat)
    ]
    if not available:
        print("No seats are available in that cabin. Original booking retained.")
        return

    print("Available seats: " + ", ".join(available))
    new_seat = input("Choose the new seat: ").strip().upper()
    if new_seat not in available:
        print("Invalid or occupied seat. Original booking retained.")
        return

    # Update inventory only after all new booking details have been validated
    seats[old_cabin][old_seat] = None
    seats[new_cabin][new_seat] = reservation_id
    reservation["class"] = new_cabin
    reservation["seat"] = new_seat

    print(
        f"Reservation {reservation_id} updated to "
        f"{new_cabin.title()} Class, seat {new_seat}."
    )
    if new_cabin != old_cabin:
        print(
            "Note: The original fare was retained. "
            "This demo does not process fare differences between cabins."
        )


# Main program

def main():
    """Run the airline reservation menu."""
    while True:
        user_interface()
        choice = input("Select an option (1-5): ").strip()

        if choice == "1":
            make_reservation()
        elif choice == "2":
            change_reservation()
        elif choice == "3":
            print_seat_map()
        elif choice == "4":
            print_reservations()
        elif choice == "5":
            print("Thank you for choosing Chaffey Airlines. Goodbye!")
            break
        else:
            print("Invalid selection. Please enter a number from 1 to 5.")


if __name__ == "__main__":
    main()
