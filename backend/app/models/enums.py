import enum


class TripStatus(str, enum.Enum):
    DRAFT = "draft"
    PLANNING = "planning"
    CONFIRMED = "confirmed"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class TravelStyle(str, enum.Enum):
    ADVENTURE = "adventure"
    LUXURY = "luxury"
    BUDGET = "budget"
    CULTURAL = "cultural"
    FAMILY = "family"
    ROMANTIC = "romantic"
    BUSINESS = "business"
    BACKPACKER = "backpacker"


class TimeOfDay(str, enum.Enum):
    MORNING = "morning"
    AFTERNOON = "afternoon"
    EVENING = "evening"
    NIGHT = "night"


class ActivityCategory(str, enum.Enum):
    FOOD = "food"
    SIGHTSEEING = "sightseeing"
    TRANSPORT = "transport"
    ACTIVITY = "activity"
    ACCOMMODATION = "accommodation"
    SHOPPING = "shopping"
    OTHER = "other"


class FlightClass(str, enum.Enum):
    ECONOMY = "economy"
    PREMIUM_ECONOMY = "premium_economy"
    BUSINESS = "business"
    FIRST = "first"


class MessageRole(str, enum.Enum):
    USER = "user"
    ASSISTANT = "assistant"
    SYSTEM = "system"
