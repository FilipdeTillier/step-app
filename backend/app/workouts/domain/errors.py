from app.workouts.domain.values import WorkoutCategory, WorkoutStatus


class WorkoutAlreadyInProgress(Exception):
    def __init__(self, user_id: int) -> None:
        super().__init__(f"User {user_id} already has a workout in progress")
        self.user_id = user_id


class WorkoutNotFound(Exception):
    def __init__(self, workout_id: int) -> None:
        super().__init__(f"Workout {workout_id} not found")
        self.workout_id = workout_id


class InvalidWorkoutTransition(Exception):
    def __init__(self, workout_id: int, status: WorkoutStatus, action: str) -> None:
        super().__init__(f"Cannot {action} workout {workout_id} in status {status}")
        self.workout_id = workout_id
        self.status = status
        self.action = action


class SpeedNotSupported(Exception):
    def __init__(self, category: WorkoutCategory) -> None:
        super().__init__(f"Speed is not supported for category {category}")
        self.category = category


class PlanNotFound(Exception):
    def __init__(self, plan_id: int) -> None:
        super().__init__(f"Plan {plan_id} not found")
        self.plan_id = plan_id


class PlanNotSupported(Exception):
    def __init__(self, category: WorkoutCategory) -> None:
        super().__init__(f"Plan is not supported for category {category}")
        self.category = category


class SetsNotSupported(Exception):
    def __init__(self, category: WorkoutCategory) -> None:
        super().__init__(f"Sets are not supported for category {category}")
        self.category = category


class WorkoutNotInProgress(Exception):
    def __init__(self, workout_id: int, status: WorkoutStatus) -> None:
        super().__init__(f"Workout {workout_id} is not in progress (status {status})")
        self.workout_id = workout_id
        self.status = status
