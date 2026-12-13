# Alpha.2 technical scope authorization

Owner-directed authorization for technical production qualification, recorded by ChatGPT following its author-side technical review. See [issue #27 decision](https://github.com/HMarcusWH/Riemann-Encabulator-2/issues/27#issuecomment-7676156077).

- Candidate: `f8169b150b069919f16097961994059162c61d1e`
- Predecessor: `f9c3d7afac9c94215509c7768f016b300a28c037`
- Canonical expected scope SHA-256: `afeb0fad6ef86045b457ac37dd36755aa2611b3105b6e69d36e314d563631b0c`
- Exact approval.json SHA-256: `d2e09b3414ea5d7785590eadd8937dd38353ec9b64c3c94b214ec741d65c14ec`
- Expected approval Git blob: `b966183ab32c8461bda5a230188f4861d8374f02`

The one-shot recording workflow serializes only the pinned reviewed expectation with that explicit authorization reference. It checks the exact file identities and commits only approval.json to this control branch. The owner must authenticate these exact bytes before dispatch. Independent source-semantic and permissions review, E6, protected production qualification, and final publication authorization remain separate. Do not merge this branch into main.
