from datetime import datetime
from system.monitor import get_system_stats
from core.task_engine import TaskEngine


class Assistant:
    def __init__(self):
        self.name = "JARVIS X"
        self.task_engine = TaskEngine()

    def process(self, command):
        command = command.strip().lower()

        if not command:
            return "Please enter a command."

        if command in ["help", "commands", "what can you do"]:
            return (
                "Available commands:\n"
                "? time - Current time\n"
                "? date - Current date\n"
                "? status - System status\n"
                "? cpu - CPU usage\n"
                "? ram - RAM usage\n"
                "? disk - Disk usage\n"
                "? uptime - System uptime\n"
                "? hello - Greeting\n"
                "? open notepad - Open Notepad\n"
                "? open calculator - Open Calculator\n"
                "? open explorer - Open File Explorer\n"
                "? open paint - Open Paint\n"
                "? open task manager - Open Task Manager\n"
                "? clear - Clear activity log"
            )

        if any(word in command for word in [
            "hello", "hi jarvis", "hey jarvis", "hello jarvis"
        ]):
            return "Hello, Sir. JARVIS X is online."

        if "time" in command:
            return datetime.now().strftime(
                "The current time is %I:%M:%S %p."
            )

        if "date" in command or "today" in command:
            return datetime.now().strftime(
                "Today's date is %d %B %Y."
            )

        if "cpu" in command:
            stats = get_system_stats()
            return f"Current CPU usage is {stats['cpu']}%."

        if "ram" in command or "memory" in command:
            stats = get_system_stats()
            return (
                f"RAM usage is {stats['ram']}%. "
                f"{stats['ram_used']:.1f} GB used out of "
                f"{stats['ram_total']:.1f} GB."
            )

        if "disk" in command or "storage" in command:
            stats = get_system_stats()
            return (
                f"Disk usage is {stats['disk']}%. "
                f"{stats['disk_used']:.1f} GB used out of "
                f"{stats['disk_total']:.1f} GB."
            )

        if "uptime" in command:
            stats = get_system_stats()
            seconds = stats["uptime"]
            days, seconds = divmod(seconds, 86400)
            hours, seconds = divmod(seconds, 3600)
            minutes, _ = divmod(seconds, 60)
            return (
                f"System uptime: {days} days, "
                f"{hours} hours and {minutes} minutes."
            )

        if "status" in command or "system" in command:
            stats = get_system_stats()
            return (
                "System status: ONLINE\n"
                f"CPU: {stats['cpu']}%\n"
                f"RAM: {stats['ram']}%\n"
                f"Disk: {stats['disk']}%"
            )

        # Try safe desktop automation before sending the request to the AI.
        task_response = self.task_engine.execute(command)
        if task_response:
            return task_response

        return (
            "I could not understand that command. "
            "Type 'help' to see available commands."
        )
