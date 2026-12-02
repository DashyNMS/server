<?php
// Opt-in first-boot setup, run by migrate.php while it holds the migration lock
// and only while LibreNMS has no users. Creates the first administrator from
// DASHYNMS_BOOTSTRAP_ADMIN_PASSWORD_FILE and, with DASHYNMS_BOOTSTRAP_API_TOKEN_FILE,
// a read-only user holding that API token for DashyNMS apps. Secrets come only
// from files and are never printed; LibreNMS stores the token as a SHA-256 hash.
use App\Facades\LibrenmsConfig;
use App\Models\User;
use Illuminate\Support\Facades\DB;
use Illuminate\Support\Facades\Validator;
use Illuminate\Validation\Rules\Password;

require __DIR__ . '/env.php';

const DASHYNMS_API_USER = 'dashynms';

function dashynms_fail(string $message): never
{
    dashynms_log("error: first-boot helper: $message");
    exit(1);
}

// The value of the file named by $name, without its trailing line break.
function dashynms_secret(string $name): ?string
{
    $file = getenv($name);
    if ($file === false || $file === '') {
        return null;
    }
    $value = is_readable($file) ? file_get_contents($file) : false;
    if ($value === false) {
        dashynms_fail("$name points to $file, which this container cannot read");
    }
    $value = rtrim($value, "\r\n");
    if ($value === '' || str_contains($value, "\n")) {
        dashynms_fail("$file must hold one line");
    }
    return $value;
}

$app = require '/opt/librenms/bootstrap/app.php';
$app->make(Illuminate\Contracts\Console\Kernel::class)->bootstrap();

$username = getenv('DASHYNMS_BOOTSTRAP_ADMIN_USERNAME') ?: 'admin';
$password = dashynms_secret('DASHYNMS_BOOTSTRAP_ADMIN_PASSWORD_FILE');
$token = dashynms_secret('DASHYNMS_BOOTSTRAP_API_TOKEN_FILE');

if ($password === null) {
    dashynms_fail('set DASHYNMS_BOOTSTRAP_ADMIN_PASSWORD_FILE');
}
if (strlen($username) > 255 || strcasecmp($username, DASHYNMS_API_USER) === 0) {
    dashynms_fail('DASHYNMS_BOOTSTRAP_ADMIN_USERNAME must be at most 255 characters and not ' . DASHYNMS_API_USER);
}
// LibreNMS's default rule also looks the password up online; first boot stays offline.
$check = Validator::make(['password' => $password], ['password' => ['required', Password::min(LibrenmsConfig::get('password.min_length', 8))]]);
if ($check->fails()) {
    dashynms_fail('the administrator password is too weak: ' . implode(' ', $check->errors()->all()));
}
// Sanctum treats "id|secret" specially, so only a plain secret maps to its hash.
if ($token !== null && ! preg_match('/^[A-Za-z0-9_-]{32,255}$/', $token)) {
    dashynms_fail('the API token must be 32 to 255 letters, digits, hyphens or underscores, such as the output of openssl rand -hex 32');
}

try {
    DB::transaction(function () use ($username, $password, $token) {
        $admin = new User(['username' => $username, 'auth_type' => 'mysql', 'descr' => 'DashyNMS first-boot helper']);
        $admin->setPassword($password);
        $admin->save();
        $admin->assignRole('admin');

        if ($token !== null) {
            // Nobody signs in as this user: it exists to own the read-only token.
            $reader = new User(['username' => DASHYNMS_API_USER, 'auth_type' => 'mysql', 'descr' => 'DashyNMS read-only API access']);
            $reader->setPassword(bin2hex(random_bytes(32)));
            $reader->save();
            $reader->assignRole('global-read');
            $reader->tokens()->create(['name' => 'DashyNMS', 'token' => hash('sha256', $token), 'abilities' => ['*']]);
        }
    });
} catch (Throwable $e) {
    // Database errors quote the statement's values, which include password hashes.
    dashynms_fail('could not create the users (' . get_class($e) . ' ' . $e->getCode() . ')');
}

dashynms_log("first-boot helper created the administrator $username" . ($token === null ? '' : ' and the read-only API user ' . DASHYNMS_API_USER));
