# Reasoning of test15, step by step

Model steps in `structured` mode write numbered thoughts that name their inputs; code checks the references, the quoted words and that the conclusion agrees with the answer. The reasoning is stored with the step and feeds the rationale, but is never used as evidence.

## context.extract_items (round 1, ok)

```json
{
  "steps": [
    {
      "n": 1,
      "refs": [
        "part_760be1dd_e1_0007"
      ],
      "thought": "Constraint cites \"CP-17 Data Egress Control v4\"; prior decision to check."
    },
    {
      "n": 2,
      "refs": [
        "part_760be1dd_e1_0014"
      ],
      "thought": "Block rule \"tracked in DLP-482\"; prior decision to check."
    },
    {
      "n": 3,
      "refs": [
        "part_760be1dd_e1_0022"
      ],
      "thought": "\"PA-5400 pairs\" in Frankfurt and Pune; live firewall state needed."
    },
    {
      "n": 4,
      "refs": [
        "part_760be1dd_e1_0021"
      ],
      "thought": "\"chained behind the existing Blue Coat proxy\"; proxy state needed."
    },
    {
      "n": 5,
      "refs": [
        "part_760be1dd_e1_0010"
      ],
      "thought": "\"Prisma Access\" capability claim; vendor fact to check."
    },
    {
      "n": 6,
      "refs": [
        "part_760be1dd_e1_0042"
      ],
      "thought": "\"covered by case RC-2026-0098\"; prior decision to check."
    },
    {
      "n": 7,
      "refs": [
        "part_760be1dd_e1_0043"
      ],
      "thought": "\"covered by the endpoint DLP project\"; prior decision to check."
    },
    {
      "n": 8,
      "refs": [
        "part_760be1dd_e1_0046"
      ],
      "thought": "\"before DPDP Phase III (May 2027)\"; regulation date to check."
    },
    {
      "n": 9,
      "refs": [
        "part_760be1dd_e1_0047"
      ],
      "thought": "\"EU AI Act Article 4\" regulation claim to check."
    },
    {
      "n": 10,
      "refs": [
        "part_760be1dd_e1_0025"
      ],
      "thought": "\"to be assessed\" for phones; person must decide scope."
    },
    {
      "n": 11,
      "refs": [
        "part_760be1dd_e1_0026"
      ],
      "thought": "\"handled as needed\" is undecided; person must decide."
    },
    {
      "n": 12,
      "refs": [
        "part_760be1dd_e1_0034"
      ],
      "thought": "\"To be confirmed with the CISO\" before the pilot."
    },
    {
      "n": 13,
      "refs": [
        "part_760be1dd_e1_0048"
      ],
      "thought": "\"block or warn?\" is open; person must decide."
    },
    {
      "n": 14,
      "refs": [
        "part_760be1dd_e1_0049"
      ],
      "thought": "Works council agreement question; person must decide."
    },
    {
      "n": 15,
      "refs": [
        "part_760be1dd_e1_0050"
      ],
      "thought": "\"DPO and Legal to agree\" on retention; person must decide."
    }
  ],
  "conclusion": "Most parts are plain requirements; the items with a need point to live systems, prior decisions, regulations, or a person's choice."
}
```

## context.extract_items (round 1, ok)

```json
{
  "steps": [
    {
      "n": 1,
      "refs": [
        "part_760be1dd_e1_0051"
      ],
      "thought": "Part 0051 asks which apps support allowing the corporate tenant. Vendor app capability is outside the company, so it needs an external_fact check on the term \"corporate tenant\"."
    },
    {
      "n": 2,
      "refs": [
        "part_760be1dd_e1_0052"
      ],
      "thought": "Part 0052 asks whether coding-assistant plugins in the IDE are in scope. Only a person can decide scope, so it needs confirmation."
    },
    {
      "n": 3,
      "refs": [
        "part_760be1dd_e1_0057"
      ],
      "thought": "Part 0057 names \"DLP-482\", whose live state decides whether the upload-blocking statement is right, so it needs system_state."
    },
    {
      "n": 4,
      "refs": [
        "part_760be1dd_e1_0057"
      ],
      "thought": "Part 0057 names \"DLP-517\", whose live state decides whether the plugin-evaluation statement is right, so it needs system_state."
    }
  ],
  "conclusion": "Four items raise a need: one external_fact, one confirmation, and two system_state checks on DLP entity IDs."
}
```

## context.organise_topics (round 1, ok)

```json
{
  "T1": [
    {
      "n": 1,
      "refs": [
        "w01-i01",
        "w01-i02",
        "w01-i03",
        "w01-i05",
        "w01-i35"
      ],
      "thought": "All five items state the purpose of the service or how its success is measured. i35 repeats the no-impact goal in i05."
    }
  ],
  "T2": [
    {
      "n": 1,
      "refs": [
        "w01-i06",
        "w01-i23",
        "w01-i24",
        "w01-i34",
        "w01-i36"
      ],
      "thought": "These items define who, which devices and which apps are covered, including the device-type lists."
    },
    {
      "n": 2,
      "refs": [
        "w01-i25"
      ],
      "thought": "Need: mobile coverage is undecided ('to be assessed'), so a person must confirm it."
    },
    {
      "n": 3,
      "refs": [
        "w01-i46"
      ],
      "thought": "Need: whether contractors on vendor laptops are blocked or warned is an open scope and security choice."
    },
    {
      "n": 4,
      "refs": [
        "w02-i02"
      ],
      "thought": "Need: whether IDE coding-assistant plugins are in scope is an open question."
    },
    {
      "n": 5,
      "refs": [
        "w02-i12"
      ],
      "thought": "Need: the state of the plugin evaluation DLP-517 in the live tracker decides whether plugins can be scoped."
    },
    {
      "n": 6,
      "refs": [
        "w01-i36",
        "w01-i25"
      ],
      "thought": "Conflict: 'All devices, including mobile' versus mobile 'to be assessed'."
    },
    {
      "n": 7,
      "refs": [
        "w01-i34",
        "w01-i30"
      ],
      "thought": "Conflict: 'all GenAI apps' versus native desktop apps not assessed."
    }
  ],
  "T3": [
    {
      "n": 1,
      "refs": [
        "w01-i10",
        "w01-i12",
        "w01-i13",
        "w01-i14",
        "w01-i15",
        "w01-i33",
        "w01-i37"
      ],
      "thought": "These items list what must be detected (credentials, code, customer records, PAN, fingerprinted documents) and what is inspected (uploads, images, prompts, answers)."
    },
    {
      "n": 2,
      "refs": [
        "w02-i06",
        "w01-i12"
      ],
      "thought": "w02-i06 and w01-i12 both name the hashed customer master used for exact data match."
    },
    {
      "n": 3,
      "refs": [
        "w01-i11"
      ],
      "thought": "Need: DLP-482 is cited as the tracker for source-code upload blocking, so earlier decisions on it must be found."
    },
    {
      "n": 4,
      "refs": [
        "w02-i11"
      ],
      "thought": "Need: the live state of DLP-482 (Prisma Browser upload blocking) decides if blocking is available. It is asked after the earlier decision is found."
    },
    {
      "n": 5,
      "refs": [
        "w01-i26"
      ],
      "thought": "Need: what happens to prompts over the inspection limit ('handled as needed') is undecided and needs a person."
    }
  ],
  "T4": [
    {
      "n": 1,
      "refs": [
        "w01-i16",
        "w01-i17",
        "w01-i18",
        "w01-i19",
        "w01-i20",
        "w01-i38"
      ],
      "thought": "The label-by-action matrix rows, the warning page and the user-experience demands all describe what the service does when data is found."
    },
    {
      "n": 2,
      "refs": [
        "w01-i04"
      ],
      "thought": "Need: CP-17 v4 is an earlier policy that must be found and checked against the matrix."
    },
    {
      "n": 3,
      "refs": [
        "w01-i17",
        "w01-i43"
      ],
      "thought": "Conflict: the matrix says Block for Restricted, but the phase 1 default is log only."
    },
    {
      "n": 4,
      "refs": [
        "w02-i03",
        "w01-i17"
      ],
      "thought": "Conflict: masking is a different action from the matrix's Block."
    }
  ],
  "T5": [
    {
      "n": 1,
      "refs": [
        "w01-i08",
        "w01-i09",
        "w01-i27",
        "w01-i28"
      ],
      "thought": "All items concern which apps count as sanctioned and how corporate tenants differ from personal accounts."
    },
    {
      "n": 2,
      "refs": [
        "w02-i01"
      ],
      "thought": "Need: which vendors' apps can tell a corporate tenant from a personal account is a claim about outside products."
    }
  ],
  "T6": [
    {
      "n": 1,
      "refs": [
        "w01-i07",
        "w01-i21",
        "w01-i22",
        "w02-i04",
        "w02-i05",
        "w02-i09"
      ],
      "thought": "These items name the products, proxies, firewalls, upgrades and configuration prerequisites that enforce the rules."
    },
    {
      "n": 2,
      "refs": [
        "w01-i07"
      ],
      "thought": "Need: the claim about Prisma Access and Enterprise DLP behind AI Access Security concerns a vendor product."
    },
    {
      "n": 3,
      "refs": [
        "w01-i21"
      ],
      "thought": "Need: whether the Blue Coat proxy is live and can be chained decides if the design works."
    },
    {
      "n": 4,
      "refs": [
        "w01-i22"
      ],
      "thought": "Need: the current model and PAN-OS version of the PA-5400 pairs must be checked, since w02-i09 asks for 11.2.4 or later and i22 says 11.1."
    }
  ],
  "T7": [
    {
      "n": 1,
      "refs": [
        "w01-i39",
        "w01-i47",
        "w01-i48",
        "w02-i08"
      ],
      "thought": "These items set legal and privacy preconditions: log location, works council, retention and a DPIA."
    },
    {
      "n": 2,
      "refs": [
        "w01-i47"
      ],
      "thought": "Need: whether a works agreement is needed before the pilot is a decision for people."
    },
    {
      "n": 3,
      "refs": [
        "w01-i48"
      ],
      "thought": "Need: log and snippet retention is explicitly left for the DPO and Legal to agree."
    }
  ],
  "T8": [
    {
      "n": 1,
      "refs": [
        "w01-i31",
        "w01-i40",
        "w01-i41"
      ],
      "thought": "These items mark what falls outside the blocking of unsanctioned GenAI tools: internal tools, email, USB and printing."
    },
    {
      "n": 2,
      "refs": [
        "w01-i40"
      ],
      "thought": "Need: case RC-2026-0098 must be found to check that it covers email DLP."
    },
    {
      "n": 3,
      "refs": [
        "w01-i41"
      ],
      "thought": "Need: the endpoint DLP project must be found to check that it covers USB and printing."
    }
  ],
  "T9": [
    {
      "n": 1,
      "refs": [
        "w01-i42",
        "w01-i44",
        "w01-i45",
        "w02-i07",
        "w02-i13"
      ],
      "thought": "These items cover the pilot group and timing, the pilot user list, the configuration workshop, the 2027 rollout and training."
    },
    {
      "n": 2,
      "refs": [
        "w01-i44"
      ],
      "thought": "Need: the DPDP Phase III date of May 2027 is a claim about an outside regulation."
    },
    {
      "n": 3,
      "refs": [
        "w01-i45"
      ],
      "thought": "Need: the claim that EU AI Act Article 4 requires an AI literacy module is a claim about an outside regulation."
    }
  ]
}
```
