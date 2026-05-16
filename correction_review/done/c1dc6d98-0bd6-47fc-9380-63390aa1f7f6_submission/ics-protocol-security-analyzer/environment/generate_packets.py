#!/usr/bin/env python3
"""Generate ICS protocol packet test data."""

import json
from datetime import datetime, timedelta

# Packet file 1: Unencrypted Modbus write commands without authentication
packets1 = {
    "protocol": "modbus",
    "packets": [
        {
            "timestamp": "2024-01-15T10:30:45.123Z",
            "source_address": "192.168.1.10",
            "destination_address": "192.168.1.20",
            "source_port": 502,
            "destination_port": 502,
            "protocol_version": "1.0",
            "function_code": 6,
            "device_address": 1,
            "register_address": 40001,
            "data_value": 100,
            "command_type": "write",
            "is_encrypted": False,
            "has_authentication": False,
            "access_level": "operator"
        },
        {
            "timestamp": "2024-01-15T10:30:46.456Z",
            "source_address": "192.168.1.10",
            "destination_address": "192.168.1.21",
            "source_port": 502,
            "destination_port": 502,
            "protocol_version": "1.0",
            "function_code": 3,
            "device_address": 2,
            "register_address": 40005,
            "data_value": None,
            "command_type": "read",
            "is_encrypted": False,
            "has_authentication": True,
            "access_level": "operator"
        }
    ]
}

# Packet file 2: DNP3 with weak access controls
packets2 = {
    "protocol": "dnp3",
    "packets": [
        {
            "timestamp": "2024-01-15T11:00:00.000Z",
            "source_address": "192.168.1.15",
            "destination_address": "192.168.1.25",
            "source_port": 20000,
            "destination_port": 20000,
            "protocol_version": "2.0",
            "function_code": 12,
            "device_address": 3,
            "register_address": None,
            "data_value": 500,
            "command_type": "write",
            "is_encrypted": True,
            "has_authentication": False,
            "access_level": "guest"
        },
        {
            "timestamp": "2024-01-15T11:00:01.000Z",
            "source_address": "192.168.1.15",
            "destination_address": "192.168.1.25",
            "source_port": 20000,
            "destination_port": 20000,
            "protocol_version": "2.0",
            "function_code": 1,
            "device_address": 3,
            "register_address": None,
            "data_value": None,
            "command_type": "read",
            "is_encrypted": True,
            "has_authentication": True,
            "access_level": "guest"
        }
    ]
}

# Packet file 3: IEC 61850 with protocol vulnerabilities
packets3 = {
    "protocol": "iec61850",
    "packets": [
        {
            "timestamp": "2024-01-15T12:00:00.000Z",
            "source_address": "192.168.1.30",
            "destination_address": "192.168.1.40",
            "source_port": 102,
            "destination_port": 102,
            "protocol_version": "1.0",
            "function_code": 83,
            "device_address": 4,
            "register_address": None,
            "data_value": 75.5,
            "command_type": "write",
            "is_encrypted": False,
            "has_authentication": True,
            "access_level": "engineer"
        },
        {
            "timestamp": "2024-01-15T12:00:01.000Z",
            "source_address": "192.168.1.30",
            "destination_address": "192.168.1.40",
            "source_port": 102,
            "destination_port": 102,
            "protocol_version": "0.9",
            "function_code": 83,
            "device_address": 4,
            "register_address": None,
            "data_value": 80.0,
            "command_type": "write",
            "is_encrypted": False,
            "has_authentication": True,
            "access_level": "engineer"
        }
    ]
}

# Packet file 4: Attack pattern - rapid write commands
base_time = datetime.fromisoformat("2024-01-15T14:00:00.000Z".replace('Z', '+00:00'))
attack_packets = []
for i in range(10):
    packet_time = base_time + timedelta(milliseconds=i * 10)
    attack_packets.append({
        "timestamp": packet_time.strftime("%Y-%m-%dT%H:%M:%S.%fZ")[:-3] + "Z",
        "source_address": "192.168.1.50",
        "destination_address": "192.168.1.20",
        "source_port": 502,
        "destination_port": 502,
        "protocol_version": "1.0",
        "function_code": 6,
        "device_address": 1,
        "register_address": 40001 + (i % 5),
        "data_value": 100 + i,
        "command_type": "write",
        "is_encrypted": False,
        "has_authentication": False,
        "access_level": None
    })

packets4 = {
    "protocol": "modbus",
    "packets": attack_packets
}

# Packet file 5: Normal secure communications (no issues)
packets5 = {
    "protocol": "modbus",
    "packets": [
        {
            "timestamp": "2024-01-15T15:00:00.000Z",
            "source_address": "192.168.1.10",
            "destination_address": "192.168.1.20",
            "source_port": 502,
            "destination_port": 502,
            "protocol_version": "1.0",
            "function_code": 3,
            "device_address": 5,
            "register_address": 40020,
            "data_value": None,
            "command_type": "read",
            "is_encrypted": True,
            "has_authentication": True,
            "access_level": "operator"
        }
    ]
}

# Packet file 6: Unauthorized commands to critical registers
packets6 = {
    "protocol": "modbus",
    "packets": [
        {
            "timestamp": "2024-01-15T16:00:00.000Z",
            "source_address": "10.0.0.100",
            "destination_address": "192.168.1.20",
            "source_port": 502,
            "destination_port": 502,
            "protocol_version": "1.0",
            "function_code": 6,
            "device_address": 1,
            "register_address": 40002,
            "data_value": 999,
            "command_type": "write",
            "is_encrypted": False,
            "has_authentication": False,
            "access_level": "operator"
        },
        {
            "timestamp": "2024-01-15T16:00:01.000Z",
            "source_address": "10.0.0.100",
            "destination_address": "192.168.1.20",
            "source_port": 502,
            "destination_port": 502,
            "protocol_version": "1.0",
            "function_code": 6,
            "device_address": 1,
            "register_address": 40003,
            "data_value": 999,
            "command_type": "write",
            "is_encrypted": False,
            "has_authentication": False,
            "access_level": "operator"
        }
    ]
}

# Write all packet files
with open("/app/packets/session1.json", "w") as f:
    json.dump(packets1, f, indent=2)

with open("/app/packets/session2.json", "w") as f:
    json.dump(packets2, f, indent=2)

with open("/app/packets/session3.json", "w") as f:
    json.dump(packets3, f, indent=2)

with open("/app/packets/session4.json", "w") as f:
    json.dump(packets4, f, indent=2)

with open("/app/packets/session5.json", "w") as f:
    json.dump(packets5, f, indent=2)

with open("/app/packets/session6.json", "w") as f:
    json.dump(packets6, f, indent=2)


