# ovh-dns

Add, list and delete the DNS records of an OVH domain from the command line. One Python file, one dependency (`requests`), a token limited to one zone.

![Terminal output of ovh_dns.py: listing a record, then adding one that already exists](docs/run.png)

## Set up once

1. Create a token limited to your domain (replace `example.com` three times, log in with your OVH account):
   `https://eu.api.ovh.com/createToken/?GET=/domain/zone/example.com/*&POST=/domain/zone/example.com/*&DELETE=/domain/zone/example.com/*`
2. Put the three values in a `.env` file, mode 600, never committed:

```
OVH_ZONE=example.com
OVH_APPLICATION_KEY=...
OVH_APPLICATION_SECRET=...
OVH_CONSUMER_KEY=...
```

3. `pip install git+https://github.com/evaspace/ovh-dns`, or put `uvx --from git+https://github.com/evaspace/ovh-dns` before each command to install nothing.

`--env FILE` or `OVH_ENV` reads another file. `--zone` or `OVH_ZONE` picks another domain. Environment variables of the same names
win over the file, so the tool also runs in CI without a file.

## Use

```sh
ovh-dns add blog                        # A record, same IP as the bare domain
ovh-dns add www.example 1.2.3.4
ovh-dns add mail --type CNAME example.com.
ovh-dns list blog
ovh-dns delete blog
```

`add` does nothing when the record is already there, and refuses to replace a record that points elsewhere.
`delete` removes every record of that name and type. Each change refreshes the zone.
It uses the European API. For an OVHcloud Canada account, set `OVH_ENDPOINT=ca` and create the token on `ca.api.ovh.com`.

## Tests

`python -m unittest test_ovh_dns` runs offline.

MIT license.
