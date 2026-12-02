<?php
// Check the external database and Redis.
//   backends.php check               one attempt, for the healthcheck
//   backends.php wait <seconds>      retry until both answer
//   backends.php wait-schema <secs>  also wait for the LibreNMS schema (probe mode)
require __DIR__ . '/env.php';

$action = $argv[1] ?? 'check';
$timeout = max(1, (int) ($argv[2] ?? 1));
$schema = $action === 'wait-schema';
$quiet = $action === 'check';
$env = dashynms_env();
$deadline = time() + ($quiet ? 0 : $timeout);

function dashynms_check_backends(array $env, bool $schema): ?string
{
    try {
        $pdo = dashynms_pdo($env);
        $pdo->query('SELECT 1');
        if ($schema) {
            $found = $pdo->query("SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = DATABASE() AND table_name = 'poller_cluster'")->fetchColumn();
            if ((int) $found === 0) {
                return 'database is reachable but the LibreNMS schema is missing; start the full server first';
            }
        }
    } catch (PDOException $e) {
        return sprintf('database %s:%s is not ready (%s)', $env['DB_HOST'], $env['DB_PORT'], $e->getCode());
    }
    try {
        dashynms_redis_ping($env);
    } catch (RuntimeException $e) {
        return sprintf('Redis %s:%s is not ready (%s)', $env['REDIS_HOST'], $env['REDIS_PORT'], $e->getMessage());
    }
    return null;
}

$last = null;
while (true) {
    $problem = dashynms_check_backends($env, $schema);
    if ($problem === null) {
        if (! $quiet) {
            dashynms_log('database and Redis are ready');
        }
        exit(0);
    }
    if (time() >= $deadline) {
        dashynms_log("error: $problem");
        exit(1);
    }
    if ($problem !== $last) {
        dashynms_log("waiting: $problem");
        $last = $problem;
    }
    sleep(2);
}
