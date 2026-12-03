<?php
// Same-origin proxy: browser -> FPP origin -> Recipes engine on 127.0.0.1.
//
// Why this exists: FPP serves its pages with a strict Content-Security-Policy
// (connect-src 'self' ...), which blocks the browser from fetching the engine's
// port (8941) directly. So the UI calls this PHP file on FPP's own origin, and
// PHP (no CSP) forwards the request to the engine over localhost and returns the
// result. Devices/IFTTT still hit the engine's /hook/ URL directly - they aren't
// subject to the page's CSP.
//
// Called as: plugin.php?plugin=fpp-Recipes&nopage=1&page=www/api.php&path=/api/...

$port = 8941;
$cfgFile = '/home/fpp/media/plugindata/fpp-Recipes/config.json';
if (is_file($cfgFile)) {
    $c = json_decode(@file_get_contents($cfgFile), true);
    if (is_array($c) && isset($c['settings']['apiPort'])) {
        $port = (int)$c['settings']['apiPort'];
    }
}

$path = isset($_GET['path']) ? (string)$_GET['path'] : '/health';
if ($path === '' || $path[0] !== '/') $path = '/' . $path;
// Only forward to our own API surface - never an open proxy.
if (!preg_match('#^/(api/|health$|hook/)#', $path)) {
    http_response_code(400);
    header('Content-Type: application/json');
    echo json_encode(['error' => 'bad path']);
    exit;
}

$url = 'http://127.0.0.1:' . $port . $path;
$method = $_SERVER['REQUEST_METHOD'] ?? 'GET';
$body = ($method === 'POST' || $method === 'PUT') ? file_get_contents('php://input') : null;

$status = 0; $ctype = 'application/json'; $out = '';

if (function_exists('curl_init')) {
    $ch = curl_init($url);
    curl_setopt_array($ch, [
        CURLOPT_RETURNTRANSFER => true,
        CURLOPT_CUSTOMREQUEST  => $method,
        CURLOPT_TIMEOUT        => 12,
        CURLOPT_HTTPHEADER     => ['Content-Type: application/json'],
    ]);
    if ($body !== null && $body !== '') curl_setopt($ch, CURLOPT_POSTFIELDS, $body);
    $resp   = curl_exec($ch);
    $status = (int)curl_getinfo($ch, CURLINFO_HTTP_CODE);
    $ct     = curl_getinfo($ch, CURLINFO_CONTENT_TYPE);
    if ($ct) $ctype = $ct;
    curl_close($ch);
    $out = ($resp === false) ? '' : $resp;
    if ($out === '' && $status === 0) { $status = 502; $out = json_encode(['error' => 'engine unreachable']); }
} else {
    $ctx = stream_context_create(['http' => [
        'method'        => $method,
        'header'        => "Content-Type: application/json\r\n",
        'content'       => $body === null ? '' : $body,
        'timeout'       => 12,
        'ignore_errors' => true,
    ]]);
    $out = @file_get_contents($url, false, $ctx);
    $status = 200;
    if (isset($http_response_header)) {
        foreach ($http_response_header as $h) {
            if (preg_match('#^HTTP/\S+\s+(\d+)#', $h, $m)) $status = (int)$m[1];
        }
    }
    if ($out === false) { $status = 502; $out = json_encode(['error' => 'engine unreachable']); }
}

http_response_code($status ?: 502);
header('Content-Type: ' . $ctype);
echo $out;
