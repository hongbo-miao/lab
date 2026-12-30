# The sample data covers only 2021-08-01, which starts at 1627776000 in Unix time
BEGIN { FS = "," }
{ sub(/\r$/, "") }
$8 == "" || $8 == "_field" || /^#/ { next }
{
  split(substr($6, 12), time, ":")
  milliseconds = (1627776000 + time[1] * 3600 + time[2] * 60 + time[3]) * 1000
  value = $8 == "state" ? "\"" $7 "\"" : $7
  printf "%s,stationID=%s %s=%s %.0f\n", $9, $10, $8, value, milliseconds
}
