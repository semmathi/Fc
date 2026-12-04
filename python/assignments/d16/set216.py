
from itertools import groupby, chain, islice
from collections import defaultdict
from functools import reduce


# 1. Generator to read and parse log files

def read_logs(filename):
    with open(filename, "r") as file:
        for line in file:
            try:
                parts = line.strip().split("|")

                if len(parts) != 4:
                    raise ValueError("Malformed log line")

                yield {
                    "time": parts[0],
                    "service": parts[1],
                    "level": parts[2],
                    "response_time": float(parts[3])
                }

            except (ValueError, IndexError) as e:
                print("Invalid Log:", e)


# 2. Use groupby, chain and islice

logs = [
    {"time": "10:00", "service": "Auth", "level": "ERROR", "response_time": 100},
    {"time": "10:00", "service": "Payment", "level": "ERROR", "response_time": 200},
    {"time": "10:00", "service": "Auth", "level": "INFO", "response_time": 150},
    {"time": "11:00", "service": "Payment", "level": "ERROR", "response_time": 300},
    {"time": "11:00", "service": "Auth", "level": "ERROR", "response_time": 250},
    {"time": "11:00", "service": "Auth", "level": "INFO", "response_time": 120}
]

sorted_logs = sorted(logs, key=lambda x: x["time"])

error_logs = [x for x in sorted_logs if x["level"] == "ERROR"]

error_counts = {
    hour: len(list(group))
    for hour, group in groupby(error_logs, key=lambda x: x["time"])
}

print("Error Counts Per Hour:", error_counts)

first_10_errors = list(islice(error_logs, 10))

print("First 10 Errors:", first_10_errors)

combined_logs = list(chain(logs, first_10_errors))

print("Combined Logs:", len(combined_logs))


# 3. defaultdict and dictionary comprehension

service_errors = defaultdict(list)

for log in logs:
    if log["level"] == "ERROR":
        service_errors[log["service"]].append(log["response_time"])

average_response = {
    service: sum(times) / len(times)
    for service, times in service_errors.items()
}

print("Errors By Service:", dict(service_errors))
print("Average Response Time:", average_response)


# 4. Use reduce to find maximum response time

max_response = reduce(
    lambda x, y: max(x, y["response_time"]),
    logs,
    0
)

builtin_max = max(logs, key=lambda x: x["response_time"])

print("Maximum Response Time:", max_response)
print("Using Built-in Max:", builtin_max)


# 5. Comprehension version and explicit loop comparison

def comprehension_errors(logs):
    return [log for log in logs if log["level"] == "ERROR"]


def loop_errors(logs):
    result = []

    for log in logs:
        if log["level"] == "ERROR":
            result.append(log)

    return result


print("Comprehension Result:", comprehension_errors(logs))
print("Loop Result:", loop_errors(logs))

assert comprehension_errors(logs) == loop_errors(logs)

print("All test cases passed!")
