<?php
// Print a new node identity as shell assignments for /data/config/identity.env.
// Every value is base64 or hex, so single quotes need no escaping.
require '/opt/librenms/vendor/autoload.php';

$vapid = Minishlink\WebPush\VAPID::createVapidKeys();
$values = [
    'DASHYNMS_NODE_ID' => bin2hex(random_bytes(7)),
    'DASHYNMS_APP_KEY' => 'base64:' . base64_encode(random_bytes(32)),
    'DASHYNMS_VAPID_PUBLIC_KEY' => $vapid['publicKey'],
    'DASHYNMS_VAPID_PRIVATE_KEY' => $vapid['privateKey'],
];
foreach ($values as $name => $value) {
    if (! preg_match('#^[A-Za-z0-9+/=:_-]+$#', $value)) {
        fwrite(STDERR, "dashynms: error: generated $name has unexpected characters\n");
        exit(1);
    }
    echo "$name='$value'\n";
}
