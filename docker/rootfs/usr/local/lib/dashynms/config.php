<?php
// LibreNMS settings for DashyNMS Server. The entrypoint writes the values read
// here to /run/dashynms/.env at every start. To add your own settings, put PHP
// files in /data/config; they load last and can override anything below.
$dashynms_env = static function (string $name) {
    $value = function_exists('env') ? env($name) : getenv($name);
    return ($value === null || $value === false || $value === '') ? null : $value;
};

$config['rrd_dir'] = '/data/rrd';
$config['log_dir'] = '/data/logs';
$config['update'] = 0;
$config['service_health_file'] = '/run/dashynms/dispatcher-health';

if ($value = $dashynms_env('RRDCACHED_SERVER')) {
    $config['rrdcached'] = $value;
}
if (($value = $dashynms_env('POLLER_GROUP')) !== null) {
    $config['distributed_poller_group'] = $value;
}
if (($value = $dashynms_env('POLLER_WORKERS')) !== null) {
    $config['service_poller_workers'] = (int) $value;
}

foreach (glob('/data/config/*.php') ?: [] as $dashynms_file) {
    include $dashynms_file;
}
unset($dashynms_env, $dashynms_file, $value);
