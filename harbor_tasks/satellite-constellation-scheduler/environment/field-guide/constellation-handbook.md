# Constellation handbook

This is a turn-based fleet game. A campaign lasts a fixed number of epochs. Each observation includes the full predicted timeline of eclipse, visibility, contacts, and station outages, plus the live fleet and target state for the current epoch. Each epoch your player assigns every satellite exactly one mode. Modes are idle, charge, radiate, image, or downlink.

Image requires a current visibility row for that satellite and target. The target must still be open. Imaging spends image_cost battery, adds image_heat, and stores one packet whose size equals the target data_size. Quality comes from the visibility row. A target may be imaged only once in the whole campaign, and only once per epoch across the fleet.

Downlink requires a current contact row, a station that is not in outage, and exclusive use of that station for the epoch. Downlink spends downlink_cost battery and adds downlink_heat. Packets leave in deadline order, breaking ties by higher priority, and only whole packets that fit the remaining station bandwidth are sent. Each fully sent packet adds priority times quality to link score and marks its target downlinked.

Charge restores charge_rate battery while the satellite is out of eclipse and cools one heat. Idle restores half charge_rate outside eclipse, otherwise spends idle_drain, and cools one heat. Radiate spends radiate_cost battery and removes radiate_cool heat.

Battery, heat, and storage may never leave their caps. A satellite that ends an epoch at heat_cap goes offline and may only idle afterward. Mandatory targets must be downlinked by the end of their deadline epoch. You win with end_reason fleet_victorious only when every mandatory target is downlinked and final score meets minimum_score. Final score is link score plus the fleet battery total divided by four, floored.
