from uuid import uuid4

class ProviderException(Exception):
    def __init__(self, message):
        super().__init__(message)


class Provider:

    def __init__(self, provider_id, name, speciality, clinic_id, active=True):
        self.provider_id = provider_id
        self.name = name
        self.speciality = speciality
        self.clinic_id = clinic_id
        self._active = active

    def __str__(self):
        return f"Provider Id: {self.provider_id}\nProvider Name: {self.name}\nSpeciality: {self.speciality}\nClinic Id: {self.clinic_id}\nActive: {'Yes' if self.active else 'No'}\n"


    # @property
    # def provider_id(self):
    #     return self._provider_id
    
    # @provider_id.setter
    # def provider_id(self, value):
    #     if self._provider_id is not None:
    #         raise ValueError("Patient Id already defined, cannot change the value.")
    #     self._provider_id = value

    @property
    def active(self):
        return self._active

    @active.setter
    def active(self, value: bool):
        self._active = value

    def update_details(self, new_name, new_speciality, new_clinic_id):
        self.name = new_name
        self.speciality = new_speciality
        self.clinic_id = new_clinic_id


def create_provider(providers: dict):
    print("\n--- Provider Registration ---")

    prov_id = input("Enter Provider's Id: ").strip()
    name = input("Enter Provider name: ").strip()
    speciality = input("Enter New Speciality: ").strip()
    clinic_id = input("Enter New Clinic Id: ").strip()
    
    if not name or not speciality or not clinic_id:
        raise ValueError("Name, Speciality and clinic id are required.")

    if prov_id in providers.keys():
        raise ProviderException("Provider id already exists!")
    
    new_provider = Provider(prov_id, name, speciality, clinic_id)
    
    providers[new_provider.provider_id] = new_provider

    print("\nRegistration successful!")
    print("Provider ID:", new_provider.provider_id)
    
    return new_provider.provider_id

def list_providers(providers: dict):
    print("\n-- Showing all Providers --")
    for provider in providers.values():
        print(provider)

def manage_providers(providers: dict):
    while True:
        print("\n--- Provider Management Menu ---")

        print("1 -> List All Providers")
        print("2 -> Create Provider")
        print("3 -> Update Provider")
        print("4 -> Switch Provider Active Status")
        print("5 -> Exit Provider Menu")

        choice = input("Enter the admin choice: ").strip()

        if choice == "1":
            list_providers(providers)
        elif choice == "2":
            try:
                provider_id = create_provider(providers)
            except ValueError as error:
                print("Error:", error)
                continue
            except ProviderException as error:
                print("Error:", error)
                continue
        elif choice == "3":
            p_id = input("Enter Provider Id: ")

            provider: Provider = providers.get(p_id)

            if provider != None:
                print("Enter New Details")
                new_name = input("Enter New Provider name: ").strip()
                new_speciality = input("Enter New Speciality: ").strip()
                new_clinic_id = input("Enter New Clinic Id: ").strip()

                provider.update_details(new_name, new_speciality, new_clinic_id)
                print("Provided Updated Successfully with the following details: ")
                print(provider)
            else:
                print("Provider Not Found, Try Again")
                continue

        elif choice == "4":
            p_id = input("Enter Provider Id: ")
            
            provider: Provider = providers.get(p_id)
                        
            if provider != None:
                confirm_change = input(f"The current active status is {provider.active}. Leave blank to set True or type f to set False: ")

                provider.active = False if confirm_change.lower() == "f" else True

                print(f"Given Provider's Active Status updated to {provider.active}")
            else:
                print("Provider Not Found, Try Again")
                continue

        elif choice == "5":
            break
            
