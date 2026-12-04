# Main entry point
# python app.py

from dotenv import load_dotenv


from domain.reminders import Reminder
from domain.admin import Admin
from domain.patient import register_patient, show_patient_menu
from domain.reminders import Scheduler
from domain.waitlist import Waitlist
from domain.changes import AppointmentChangeService
from scripts.seed import create_demo_state

load_dotenv('.env.local')


def main():
    state = create_demo_state()
    waitlist = Waitlist(
        state["patients"],
        state["providers"],
        state["slots"],
        state["appointments"],
        state["idempotency_records"],
    )
    scheduler = Scheduler(
        state["reminder_queue"],
        state["reminders"],
        state["appointments"],
        state["patients"],
        poll_interval=30,
        waitlist=waitlist,
    )
    change_service = AppointmentChangeService(
        slots=state["slots"],
        appointments=state["appointments"],
        waitlist=waitlist,
        scheduler=scheduler,
    )
    scheduler.start()

    while True:
        print("========== WELCOME TO PATIENT SCHEDULING SYSTEM ==========")
        print("Who do you want to log in as?")
        print("Type 1 to use as Admin")
        print("Type 2 to use as Patient")
        print("Type 3 to exit")
        ch = input("Type your option and enter: ").strip()

        match ch:
            case "1":
                admin = Admin(
                    state["patients"],
                    state["providers"],
                    state["slots"],
                    state["appointments"],
                    scheduler=scheduler,
                )
                admin.show_admin_menu()
            case "2":
                while True:
                    print("\n========== PATIENT ACCESS ==========")
                    print("1. Register New Patient")
                    print("2. Continue as Existing Patient")
                    print("3. Return to Main Menu")
                    patient_choice = input("Enter your choice: ").strip()

                    if patient_choice == "1":
                        try:
                            patient_id = register_patient(
                                state["patients"]
                            )
                        except ValueError as error:
                            print("Error:", error)
                            continue
                    elif patient_choice == "2":
                        patient_id = input("Enter your Patient ID: ").strip()
                        
                        if patient_id not in state["patients"]:
                            print("Patient not found. Please register first.")
                            continue

                        show_patient_menu(
                            patient_id,
                            state["patients"],
                            state["slots"],
                            state["appointments"],
                            state["idempotency_records"],
                            state["reminders"],
                            state["reminder_queue"],
                            waitlist,
                            change_service,
                        )
                    elif patient_choice == "3":
                        break
                    else:
                        print("Invalid choice. Please try again.")
                        continue
            case "3":
                print("Exiting Application")
                break
            case _:
                print("Please enter the correct option.")

    scheduler.stop()


if __name__ == "__main__":
    main()