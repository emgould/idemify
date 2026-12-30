// Paragraphs and code blocks are shared between static HTML and plain text.
export const home = {
  slug: '', title: 'Idemify — Coordinate AI agents across tools',
  description: 'Explore the open Idemify registry and see how two independent AI agents coordinate edits to the same file.',
};

export const guides = [
  {
    slug: 'agent-coordination', title: 'How AI agents recognize the same file',
    h1: 'Are both agents editing the same file?',
    description: 'Resolve two tool requests to one file ID and decide which edits can safely run in parallel.',
    demo: 'demo', related: ['agent-locking', 'registry'],
    content: [
      'An MCP tool gets a Drive link. A LangGraph node gets a search result named Budget. Each connector checks the target through its authorized account and resolves file_id abc. Both use the same reviewed file definition offline.',
      {code: 'MCP        abc → idemify:file/google.com/items/abc\nLangGraph  abc → idemify:file/google.com/items/abc\nOther file def → idemify:file/google.com/items/def'},
      'A rename preserves the ID. A copy with the original name has its own ID. Stop if the search returns two plausible targets. A display name alone cannot resolve the ambiguity.',
      'An activity record lets a peer see work in progress. It cannot block a rename. Independent edits to abc and def can overlap if they share no other mutable state. For competing renames of abc, have both writers acquire the same key in one namespace at one authority.',
      'Compare the unguarded and guarded write logs in the cross-framework example. It uses a synthetic file in place of a live Drive account.',
    ],
    sources: ['docs/agent-coordination.md', 'examples/cross-framework/README.md'],
  },
  {
    slug: 'agent-locking', title: 'Shared locks for competing AI agents',
    h1: 'How do competing writers take turns?',
    description: 'Run two Rust gateways against one etcd member and follow a lock from acquisition through release and expiry.',
    demo: 'demo', related: ['mcp', 'agent-coordination'],
    content: [
      'On Linux or macOS with Python 3.12, stable Rust and etcd v3 on PATH, run this from the checkout root on an isolated machine. The demo starts a disposable local member with unauthenticated loopback ports.',
      {code: 'cargo build --locked --manifest-path examples/etcd/Cargo.toml\nPYTHONPATH="$PWD/sdk/python" python examples/etcd/demo.py'},
      'Expect one grant and 15 conflicts. The two gateways share a key, namespace and authority. Only the current holder may write. After the write finishes, it releases with its ownership token. Replaying an old conflict returns that conflict. Make a fresh acquisition and recheck the file version before applying an edit.',
      'The demo also lets a lease expire and checks that a stale release leaves the successor in place. Stop starting writes when ownership is uncertain. Expiry cannot cancel an in-flight request. Use a target-side version check where available and reconcile unknown outcomes before retrying.',
    ],
    sources: ['examples/etcd/README.md', 'specifications/COORDINATION-PROTOCOL.md', 'sdk/CPS.md'],
  },
  {
    slug: 'agent-access-control', title: 'Agent permissions for calendar and email',
    h1: 'What exactly did the user approve?',
    description: 'Scope a meeting approval to one edit and check every To, Cc and Bcc destination before sending mail.',
    demo: 'access', related: ['agent-governance', 'mcp'],
    content: [
      'Suppose Agent A may move meeting 42 from 10 to 11. Bind the approval to that agent, calendar, event, action and proposed time. Reload the event after the prompt. A new time, a different agent or a stale event requires a new decision.',
      'For mail, the host checks the sender, draft and complete envelope. Alex and Sam are on the work account allowlist. Lee is outside it.',
      {code: 'To Alex, Cc Sam             → allow one send\nAdd Bcc Lee, ask policy     → prompt for this draft\nAdd Bcc Lee, reject policy  → deny the entire send\nMalformed Bcc               → deny before prompting'},
      'Try adding Lee after approval. Discard the old decision and evaluate the changed message. The host enforces policy even if a lock is available. These MCP examples use a synthetic calendar and outbox.',
    ],
    sources: ['examples/authorization/README.md', 'examples/mail-approval/README.md'],
  },
  {
    slug: 'agent-governance', title: 'One agent policy across Gmail and Graph',
    h1: 'How can a policy follow an action across tools?',
    description: 'Map two email connectors to one operation and add a company refund threshold with the experimental action taxonomy.',
    demo: 'governance', related: ['agent-access-control', 'registry'],
    content: [
      'A support agent chooses a mail connector. Trusted adapters map both calls to the same send operation. The host checks the role and recipient separately, so changing connectors cannot bypass the partner list.',
      {code: 'Gmail → idemify:action/mail/send → approved partner → allow\nGraph → idemify:action/mail/send → approved partner → allow'},
      'For invoice 42, Acme adds a private action definition. The host compares integer USD cents and denies unmatched operations.',
      {code: 'idemify:action/acme.example/payment/refund\nSupport requests 10000 cents → allow\nSupport requests 10001 cents → require finance approval'},
      'Run python examples/governance/run.py after exporting the registry. Change the target and inspect the decision. The action taxonomy is experimental. The adapters simulate requests without contacting either mail provider.',
    ],
    sources: ['examples/governance/README.md', 'examples/governance/run.py'],
  },
  {
    slug: 'mcp', title: 'Resource identity inside an MCP tool call',
    h1: 'Where should an MCP tool acquire a lock?',
    description: 'Trace a rename_file request through target resolution, host authorization, contention and release.',
    demo: 'demo', related: ['agent-access-control', 'agent-locking'],
    content: [
      'Place the guard inside the server tool that owns the write credentials. Resolve the supplied ID against the authorized account. Derive the key from the resolved object and check permission for the caller and proposed name.',
      {code: 'rename_file("abc", "Forecast")\n→ idemify:file/google.com/items/abc\n→ denied? return without writing\n→ authorized? acquire at the shared authority\n→ conflict? return without writing\n→ current grant? recheck, rename, then release'},
      'Keep the ownership token inside the server. If acquisition times out, recover the outcome before proceeding. Another connector must use the same namespace, key and authority for exclusion to work.',
      'Run the MCP and LangGraph walkthrough. While MCP holds the grant, expect zero extra edits from LangGraph. A fresh call after release adds one edit to the synthetic log.',
    ],
    sources: ['examples/mcp/README.md', 'examples/cross-framework/README.md', 'specifications/CPS-HTTP.md'],
  },
  {
    slug: 'registry', title: 'Build a resource URI from the Idemify registry',
    h1: 'How does a definition become a URI?',
    description: 'Select a file definition, encode raw attributes once and spot invalid input before a coordinated write.',
    demo: 'registry', related: ['sdks', 'agent-coordination'],
    content: [
      'Load a validated snapshot and select file, google.com, item. The definition requires file_id. Pass the raw string with its original case. The SDK encodes each attribute as one segment.',
      {code: 'Template  idemify:file/google.com/items/{file_id}\nRaw       a/b%20\nResult    idemify:file/google.com/items/a%2Fb%2520\nEmpty ID  invalid_attributes'},
      'The slash becomes %2F and the literal percent becomes %25. Try the raw input in the explorer. Stop on missing attributes or an unknown selector. Successful construction says nothing about whether a provider accepts that synthetic ID.',
      'Use a reviewed public definition for shared resources. For internal objects, distribute the same private definition to participating connectors. Keep private records out of the public catalog.',
    ],
    sources: ['registry/CATALOG.md', 'registry/CONTRIBUTING.md', 'specifications/RESOURCE-IDENTIFICATION.md'],
  },
  {
    slug: 'sdks', title: 'Idemify SDKs for Python, Rust, Go and TypeScript',
    h1: 'Do all four SDKs produce the same key?',
    description: 'Run four source examples against one registry snapshot and compare their exact output for file abc.',
    demo: 'start', related: ['registry', 'examples'],
    content: [
      'From the checkout root, install the CLI in a virtual environment and export one snapshot. Run each command from its indicated SDK directory with the corresponding toolchain installed.',
      {code: 'python -m pip install ./tools/registry\nidemify registry export --output registry.json'},
      {file: 'sdk/python/example.py', command: 'python example.py ../../registry.json'},
      {file: 'sdk/rust/examples/identify.rs', command: 'cargo run --example identify -- ../../registry.json'},
      {file: 'sdk/go/examples/identify/main.go', command: 'go run ./examples/identify ../../registry.json'},
      {file: 'sdk/typescript/example.ts', command: 'npm ci --ignore-scripts && npm run build && node dist/example.js ../../registry.json'},
      'Each program should print exactly the following identifier offline. No lock or permission is granted.',
      {code: 'idemify:file/google.com/items/abc'},
      'For a GitHub prerelease, when available, verify the tag and checksums for one asset set. Install the local Python wheel with pip or the npm tarball with npm install. Extract the Go archive for a local replace or the Rust crate for a Cargo path dependency. Supply registry.json separately. See the release instructions for package imports.',
    ],
    sources: ['sdk/README.md', 'sdk/CPS.md', 'RELEASE.md'],
  },
  {
    slug: 'examples', title: 'Runnable agent coordination examples',
    h1: 'Which example should I run first?',
    description: 'Start with an offline Python file identifier, then choose a policy, MCP or shared-lock walkthrough.',
    demo: 'examples', related: ['sdks', 'mcp'],
    content: [
      'For identity alone, use Python 3.12 in a virtual environment at the checkout root. No cloud account is needed.',
      {code: 'python -m pip install ./tools/registry\nidemify registry export --output registry.json\npython sdk/python/example.py registry.json'},
      'Expect idemify:file/google.com/items/abc. This tests local construction only. To compare host decisions, run python examples/governance/run.py in the same environment.',
      'For interactive approval, use the Python MCP calendar example with its stdio dependencies. For competing edits, use the cross-framework setup on Linux or macOS with Python 3.12, Rust and etcd v3. Compare MCP and LangGraph against the same synthetic file before adding another adapter.',
      'For a single local HTTP authority with activity records, try the Rust and SQLite server. Its state is separate from the etcd demo. Neither demonstration certifies a production provider.',
    ],
    sources: ['README.md', 'examples/governance/README.md', 'examples/authorization/README.md', 'examples/cross-framework/README.md', 'examples/cps-server/README.md', '.github/workflows/coordination-demos.yml'],
  },
];

export const founder = {
  name: 'Eric Gould',
  github: 'https://github.com/emgould',
};

export const about = {
  slug: 'about', title: 'About Idemify and its founder',
  h1: 'About Idemify',
  description: 'Idemify is an open, platform-independent draft standard for identifying shared resources and coordinating work across AI agents.',
  sections: [
    ['Why shared identity matters',
      'One assistant opens a calendar event from a link. Another finds it in a search. Before they can coordinate a change, both need to recognize the same meeting. Idemify gives developers a common way to name that meeting across tools.',
      'Tools can construct identifiers offline. Each host decides what its agents may do. Teams that need exclusive access can choose a coordination provider and agree on a shared namespace and key.'],
    ['Who leads the project?',
      'Eric Gould founded Idemify while designing Phanify, an upcoming open-source unified AI workspace. He serves as Idemify’s Founding Steward. During the founding period, he maintains the registry and SDKs, reviews contributions and oversees releases. He also appoints maintainers and resolves disagreements about project direction.',
      'The code, registry and specifications are MIT licensed. Anyone can implement the draft, extend a definition or operate a coordination service.'],
    ['Help shape the draft',
      'Bring an example of two tools that refer to the same object differently. Use synthetic IDs to show which requests should resolve to the same key and which should stay separate. Open an issue on GitHub or propose a registry definition.'],
  ],
};

export const story = {
  slug: 'why-i-created-idemify', title: 'Why I Created Idemify — Eric Gould',
  h1: 'Why I Created Idemify',
  description: 'Eric Gould explains how building Phanify led him to create Idemify so AI agents from different providers can recognize duplicate work.',
  lead: 'While designing Phanify, an upcoming open-source unified AI workspace, I kept coming back to one question.',
  opening: [
    'If one agent can spin up a swarm of subagents from different providers, all acting on my behalf, how does each know what the others are doing?',
    'And how do we prevent them from doing the same thing twice?',
  ],
  sections: [
    ['Where does idempotency fit in?',
      'When I build an application, I can give a request an idempotency key. If the application retries that request, the service can recognize the key and avoid repeating the work.',
      'But two agents can arrive at the same task independently. Each can generate a perfectly valid key of its own. How would either know to use the same key as the other?',
      'That’s what led me to create Idemify. Before agents can avoid duplicating work, they need a common way to describe what they’re trying to do and what it would affect.'],
    ['Two requests, one change',
      'Imagine I ask an assistant to move Wednesday’s board meeting to Thursday. A second agent picks up the same task through a different tool. One starts with a link to the invitation. The other finds it by searching my calendar.',
      'If I lock each request by its own ID, both agents can acquire a lock. Both are about to send everyone the same calendar update.',
      'I started looking for a protocol that would let an agent express what it was trying to do in terms another agent could understand. I wanted the second agent to be able to ask, “Is someone already moving this meeting to Thursday?”'],
    ['What the agents need to agree on',
      'The first step is to give both tools a way to identify the same meeting. Once they resolve the invitation, they can use a shared definition to build the same URI.',
      'If both tools coordinate on that URI, the second agent can wait its turn and read the invitation again. If the meeting is already on Thursday, it can skip the update. If its job was to add a guest, it still has work to do.',
      'That distinction is why I want to go beyond naming resources. We’re experimenting with ways to name actions too. The application still needs to compare the details of the proposed change and decide what to do.'],
    ['Why this belongs to a community',
      'If I solved this only inside Phanify, what would happen when an agent outside the workspace tried to move the same meeting? I want an agent I use today and one you build tomorrow to be able to coordinate, even if we never choose the same platform or provider.',
      'That’s why I want Idemify to become a community-led, extensible standard. A company can define its own operations privately and use a public vocabulary where it works with others.',
      'What would two agents in your world have to agree on before one could safely say, “That’s already been taken care of”? I’d like to hear that example.'],
  ],
};
