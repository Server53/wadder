# WAdder
Whitelist Adder for Minecraft Server53

# Setup
Create a `.env` file with the following variables:
```shell
WADDER_PASSWORD_HASH=<password-required-to-enter-usernames-in-md5-hexdigest>
WADDER_WHITELIST_DIR=</path/to/directory/containing/whitelist.json>
WADDER_WHITELIST_PATH=/data/whitelist.json
WADDER_MCRCON_HOST=<host.where.minecraft.server.is>
WADDER_MCRCON_PORT=<25575-or-something-else>
WADDER_MCRCON_PASSWORD=<password-for-mcrcon-defined-in-server.properties>
```

`WADDER_WHITELIST_DIR` is mounted into the container at `/data`, so
`WADDER_WHITELIST_PATH` is always `/data/whitelist.json` and does not change
between deployments. The file must exist before the first start:

```shell
mkdir -p "$WADDER_WHITELIST_DIR" && echo '[]' > "$WADDER_WHITELIST_DIR/whitelist.json"
```

Run with:

```shell
docker compose up -d --build
```