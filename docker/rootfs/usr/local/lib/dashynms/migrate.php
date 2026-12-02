<?php
// Run LibreNMS migrations, and the opt-in first-boot helper, while holding a
// MariaDB named lock, so only one full-mode container does so at a time.
// Prints the number of users.
require __DIR__ . '/env.php';

$timeout = max(1, (int) ($argv[1] ?? 300));
$env = dashynms_env();
$pdo = dashynms_pdo($env);

function dashynms_run(array $command): void
{
    $process = proc_open($command, [0 => ['file', '/dev/null', 'r'], 1 => STDERR, 2 => STDERR], $pipes, '/opt/librenms');
    $status = $process === false ? 1 : proc_close($process);
    if ($status !== 0) {
        dashynms_log('error: ' . implode(' ', $command) . " exited with status $status");
        exit(1);
    }
}

// MariaDB drops named locks when the session closes, so keep this idle
// session open for longer than any migration run.
$pdo->exec('SET SESSION wait_timeout = 86400');
dashynms_log('waiting for the migration lock');
$locked = $pdo->query('SELECT GET_LOCK(' . $pdo->quote('dashynms.migrate') . ", $timeout)")->fetchColumn();
if ((int) $locked !== 1) {
    dashynms_log("error: another container held the migration lock for more than {$timeout}s");
    exit(1);
}
try {
    dashynms_log('applying database migrations');
    dashynms_run(['php', 'lnms', 'migrate', '--force', '--no-interaction', '--no-ansi']);
    dashynms_run(['php', 'lnms', 'db:seed', '--force', '--no-interaction', '--no-ansi']);
    // Probes share the dispatcher work through Redis, which LibreNMS only
    // allows when distributed polling is enabled in the database.
    dashynms_run(['php', 'lnms', 'config:set', '--no-interaction', '--no-ansi', 'distributed_poller', 'true']);
    if (getenv('DASHYNMS_BOOTSTRAP_ADMIN_PASSWORD_FILE')) {
        if ((int) $pdo->query('SELECT COUNT(*) FROM users')->fetchColumn() === 0) {
            dashynms_run(['php', __DIR__ . '/bootstrap.php']);
        } else {
            dashynms_log('first-boot helper skipped: LibreNMS already has users');
        }
    }
} finally {
    $pdo->query('SELECT RELEASE_LOCK(' . $pdo->quote('dashynms.migrate') . ')');
}
echo (int) $pdo->query('SELECT COUNT(*) FROM users')->fetchColumn(), "\n";
