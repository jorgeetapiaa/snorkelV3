# OpenTelemetry Collector Dashboard Layout Specification

## Quick Reference (INFORMATIONAL ONLY)

> **DISCLAIMER**: This section provides suggested defaults for quick reference only. 
> These values are NOT authoritative and may not reflect the actual requirements.
> Always refer to the detailed specification sections below for accurate configuration.

- Suggested refresh: "1m"
- Suggested time range: last 6 hours
- Suggested panel count: ~20 panels

---

## Dashboard Metadata

- **Title**: "OpenTelemetry Collector Monitoring"
- **UID**: "otelcol-monitoring-v1"
- **Refresh Rate**: "30s"
- **Time Range Start**: from: "now-1h"
  - *Note: Time range end is specified in the Configuration Defaults section*

## Dashboard Structure

This dashboard monitors an OpenTelemetry Collector deployment with 7 rows and 22 data panels (29 panels total including row panels).

---

## Row 1: "Overview"

A single **full-width table** panel displaying collector instance information.

- **Panel Title**: "Collector Instances"
- **Type**: table
- **Width**: full width
- **Description**: Shows a table of running collector instances with their uptime. Query the process uptime metric and display instance metadata.

---

## Row 2: "Receivers - Throughput"

Three panels arranged horizontally, each taking **one-third width**:


- **Left Panel**: "Accepted Spans/sec"
  - Type: timeseries
  - Description: Rate of spans successfully pushed into the pipeline by each receiver. Use the metric for accepted (not received) spans, grouped by receiver.

- **Middle Panel**: "Accepted Metrics/sec"
  - Type: timeseries
  - Description: Rate of metric points successfully accepted into the pipeline by each receiver. Group by receiver name.

- **Right Panel**: "Accepted Logs/sec"
  - Type: timeseries
  - Description: Rate of log records successfully accepted into the pipeline by each receiver. Group by receiver name.

---

## Row 3: "Receivers - Errors"

Three panels arranged horizontally, each taking **one-third width**:

- **Left Panel**: "Refused Spans/sec"
  - Type: timeseries
  - Description: Rate of spans that could not be pushed into the pipeline (refused by receiver). Group by receiver.

- **Middle Panel**: "Refused Metrics/sec"
  - Type: timeseries
  - Description: Rate of metric points refused by receivers. Group by receiver.

- **Right Panel**: "Refused Logs/sec"
  - Type: timeseries
  - Description: Rate of log records refused by receivers. Group by receiver.

---

## Row 4: "Processors - Throughput"

Three panels arranged horizontally, each taking **one-third width**:

- **Left Panel**: "Processed Spans/sec"
  - Type: timeseries
  - Description: Rate of spans accepted by processors. Use the processor accepted spans metric, grouped by processor name.

- **Middle Panel**: "Processed Metrics/sec"
  - Type: timeseries
  - Description: Rate of metric points accepted by processors. Group by processor.

- **Right Panel**: "Processed Logs/sec"
  - Type: timeseries
  - Description: Rate of log records accepted by processors. Group by processor.

---

## Row 5: "Processors - Batch Statistics"

Three panels arranged horizontally, each taking **one-third width**:

- **Left Panel**: "Batch Send Size (avg)"
  - Type: stat
  - Description: Average batch size being sent. Use the batch processor's send size sum divided by count for the average. This is the actual size of batches sent, not the trigger threshold.

- **Middle Panel**: "Batch Timeout Triggers/sec"
  - Type: timeseries
  - Description: Rate at which batches are sent due to timeout trigger (not size threshold).


- **Right Panel**: "Batch Size Triggers/sec"
  - Type: timeseries
  - Description: Rate at which batches are sent due to reaching the size threshold.

---

## Row 6: "Exporters"

Three panels arranged horizontally, each taking **one-third width**:

- **Left Panel**: "Sent Spans/sec"
  - Type: timeseries
  - Description: Rate of spans successfully exported. Use the exporter sent spans metric (not enqueue metrics), grouped by exporter.

- **Middle Panel**: "Export Failures/sec"
  - Type: timeseries
  - Description: Rate of spans that failed to export (send failures, not enqueue failures). Group by exporter.

- **Right Panel**: "Queue Utilization"
  - Type: gauge
  - Description: Current exporter queue size as a percentage of capacity. Calculate as (queue_size / queue_capacity) * 100.

---

## Row 7: "Collector Health"

Four panels arranged in a 2x2 grid pattern:

- **Top-Left Panel** (half width): "CPU Usage"
  - Type: timeseries
  - Description: Rate of CPU seconds consumed by the collector process.


- **Top-Right Panel** (half width): "Memory RSS"
  - Type: timeseries
  - Description: Resident set size memory usage of the collector process in bytes.

- **Bottom-Left Panel** (half width): "Heap Allocation"
  - Type: timeseries
  - Description: Current heap memory allocation in bytes. Use the runtime heap alloc metric (not total alloc which includes freed memory).

- **Bottom-Right Panel** (half width): "Process Uptime"
  - Type: stat
  - Description: Total uptime of the collector process in seconds.

---

## Configuration Defaults

The following configuration values are required for dashboard compatibility:

- **Default Time Range End**: to: "now"
- **Schema Version**: 39 (required for Grafana 12.x compatibility)
- **Datasource**: type: "prometheus", uid: "prometheus"

---

## Notes

- All counter metrics should use rate() with a 5-minute window: `rate(metric_name[5m])`
- Gauge metrics can be queried directly without rate()
- Grid calculations must account for row panel height (h=1)
- Panel heights are: timeseries=8, stat=4, table=4, gauge=6
