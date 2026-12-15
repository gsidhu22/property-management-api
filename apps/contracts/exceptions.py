class ContractError(Exception):
    """Base class for contract domain errors."""


class InvalidContractDates(ContractError):
    pass


class UnitAlreadyBooked(ContractError):
    def __init__(self, conflicting_contract_id: int | None = None):
        self.conflicting_contract_id = conflicting_contract_id
        super().__init__("This unit is already booked for overlapping dates.")
