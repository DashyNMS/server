# Connect DashyNMS apps

DashyNMS Desktop, Mobile and MCP talk to the LibreNMS API on your server. Each needs the server's address and an API token.

## Before you start

- The apps need to reach the address in `APP_URL`. If they run on other machines, [publish the web UI](full-server.md#publish-the-web-ui) first. Phones away from your network need a VPN.
- Get an API token. Either:
  - use the token from the [first-boot helper](first-boot-helper.md), or
  - create one in LibreNMS: open the settings menu, then **API → API Tokens**, and create a token for the user the app should act as.

A token for a `global-read` user, such as the first-boot helper's, can see everything and can't change devices, settings, users or alerts, which suits DashyNMS MCP and dashboards. LibreNMS still lets such a token add event log entries and ask for a device to be rediscovered, so treat it as a secret like any other token. To acknowledge alerts or change anything from Desktop or Mobile, use a token for a user that's allowed to.

## DashyNMS Desktop

1. Open DashyNMS and type the server's address, for example `https://librenms.example.net`.
2. Choose **Sign in with LibreNMS** and sign in on the server's own page. DashyNMS creates a token for itself. This needs an `https` address.
3. Or choose **Use an API token instead** and paste a token.

See the [Desktop guide](https://github.com/DashyNMS/desktop/wiki) for more.

## DashyNMS Mobile

Install it on iPhone or iPad from the [App Store](https://apps.apple.com/app/dashynms/id6761732613). Open the app, enter the server's address and paste a token. If Desktop is already signed in, you can also scan the sign-in code it shows under **Settings → Server**.

## DashyNMS MCP

Set `LIBRENMS_URL` to the server's address and `LIBRENMS_TOKEN` to a token for a `global-read` user. For example, with Claude Code:

```sh
claude mcp add dashynms -e LIBRENMS_URL=https://librenms.example.net -e LIBRENMS_TOKEN=your-token -- docker run -i --rm -e LIBRENMS_URL -e LIBRENMS_TOKEN ghcr.io/dashynms/mcp:latest
```

See the [MCP README](https://github.com/DashyNMS/mcp#set-it-up) for other clients.

## Check the token works

From a machine that can reach the server:

```sh
curl -H "X-Auth-Token: your-token" https://librenms.example.net/api/v0/system
```

A JSON reply means the token and address are right. `401` means LibreNMS doesn't recognise the token.
