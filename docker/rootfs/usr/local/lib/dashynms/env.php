<?php
// Read the .env file written by the entrypoint with the same parser Laravel uses.
require_once '/opt/librenms/vendor/autoload.php';

function dashynms_env(string $dir = '/run/dashynms'): array
{
    try {
        return Dotenv\Dotenv::createArrayBacked($dir, '.env')->load();
    } catch (Dotenv\Exception\ExceptionInterface $e) {
        fwrite(STDERR, "dashynms: error: cannot read $dir/.env; has the container finished starting?\n");
        exit(1);
    }
}

function dashynms_log(string $message): void
{
    fwrite(STDERR, "dashynms: $message\n");
}

function dashynms_pdo(array $env): PDO
{
    $dsn = sprintf('mysql:host=%s;port=%d;dbname=%s;charset=utf8mb4', $env['DB_HOST'], (int) $env['DB_PORT'], $env['DB_DATABASE']);
    return new PDO($dsn, $env['DB_USERNAME'], $env['DB_PASSWORD'], [
        PDO::ATTR_ERRMODE => PDO::ERRMODE_EXCEPTION,
        PDO::ATTR_TIMEOUT => 5,
    ]);
}

// Send one RESP command and return the reply line.
function dashynms_redis_command($socket, array $args): string
{
    $command = '*' . count($args) . "\r\n";
    foreach ($args as $arg) {
        $command .= '$' . strlen($arg) . "\r\n" . $arg . "\r\n";
    }
    fwrite($socket, $command);
    $reply = fgets($socket);
    return $reply === false ? '' : rtrim($reply, "\r\n");
}

function dashynms_redis_ping(array $env): void
{
    $socket = @stream_socket_client(sprintf('tcp://%s:%d', $env['REDIS_HOST'], (int) $env['REDIS_PORT']), $errno, $error, 5);
    if ($socket === false) {
        throw new RuntimeException("cannot connect: $error");
    }
    stream_set_timeout($socket, 5);
    try {
        if (($env['REDIS_PASSWORD'] ?? '') !== '') {
            $auth = isset($env['REDIS_USERNAME']) ? ['AUTH', $env['REDIS_USERNAME'], $env['REDIS_PASSWORD']] : ['AUTH', $env['REDIS_PASSWORD']];
            $reply = dashynms_redis_command($socket, $auth);
            if ($reply !== '+OK') {
                throw new RuntimeException('authentication failed');
            }
        }
        $reply = dashynms_redis_command($socket, ['PING']);
        if ($reply !== '+PONG') {
            throw new RuntimeException('unexpected reply ' . substr($reply, 0, 60));
        }
    } finally {
        fclose($socket);
    }
}
