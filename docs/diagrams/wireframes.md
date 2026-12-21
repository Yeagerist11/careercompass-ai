# Low-fidelity desktop and mobile wireframes

All text and values in these wireframes are illustrative interface placeholders. Controls indicate planned real functionality. Desktop app pages share the sidebar/topbar, shown in the first dashboard frame. At mobile widths the navigation becomes a drawer, and columns stack in reading order.

## 1. Landing

```text
┌───────────────────────────────────────────────────────────────────┐
│ CareerCompass AI                 How it works   [Sign in] [Start] │
├───────────────────────────────────────────────────────────────────┤
│ Understand your skills.         ┌───────────────────────────────┐ │
│ Discover your gaps.             │ Example role match (demo)     │ │
│ Build your career.              │ Readiness / skill evidence    │ │
│ Career preparation workflow     │ Required gaps → learning plan │ │
│ [Create free account]           └───────────────────────────────┘ │
├───────────────────────────────────────────────────────────────────┤
│ Upload or enter profile │ Compare requirements │ Plan and learn   │
│ Privacy / compatibility explanation               [Get started]  │
└───────────────────────────────────────────────────────────────────┘
```

## 2. Sign in and registration

```text
┌───────────────────────────────────────────────────────────────┐
│ CareerCompass AI                                          Home│
│                  ┌──────────────────────┐                     │
│                  │ Sign in              │                     │
│                  │ Email    [_________] │                     │
│                  │ Password [_________] │                     │
│                  │ [Sign in]            │                     │
│                  │ New? Create account  │                     │
│                  └──────────────────────┘                     │
└───────────────────────────────────────────────────────────────┘
```

```text
┌───────────────────────────────────────────────────────────────┐
│ CareerCompass AI                                          Home│
│              ┌──────────────────────────────┐                 │
│              │ Create account               │                 │
│              │ Display name [_____________] │                 │
│              │ Email        [_____________] │                 │
│              │ Password     [_____________] │                 │
│              │ Password requirements / error│                 │
│              │ [Create account]             │                 │
│              │ Already registered? Sign in  │                 │
│              └──────────────────────────────┘                 │
└───────────────────────────────────────────────────────────────┘
```

## 3. Dashboard

```text
┌───────────────┬──────────────────────────────────────────────────┐
│ CareerCompass │ Dashboard                [Theme] [Profile menu] │
│ [Collapse]    │ Target role [Select ▼]                          │
│ Dashboard     ├───────────────────────────┬──────────────────────┤
│ My Profile    │ Compatibility [score/100] │ Skill evidence       │
│ Resume        │ Mode + explanation        │ [stacked bar / text] │
│ Jobs          ├───────────────────────────┼──────────────────────┤
│ Skill gaps    │ Priority gaps             │ Learning progress    │
│ Assessments   │ Required / partial rows   │ Tasks done / total   │
│ Roadmap       │ [See gaps]                │ [Continue plan]      │
│ Simulator     ├───────────────────────────┴──────────────────────┤
│ Settings      │ Recommended saved jobs [list] | Assessment history│
└───────────────┴──────────────────────────────────────────────────┘
```

## 4. My Profile

```text
┌────────────────────────────────────────────────────────────────┐
│ My profile                                   [Review & confirm]│
│ [General] [Education] [Experience] [Projects] [Certifications]  │
│ Headline [________________]  Target roles [Select ▼]           │
│ Summary  [____________________________________________]        │
│ Work experience known? [Yes/No]    Weekly hours [__]            │
│ Skills                           [Add skill]                   │
│ React          Confirmed claim    [edit] [remove]               │
│ TypeScript     Assessment evidence  [View result]               │
│ Education / experience item cards with [Add], [Edit], [Delete]  │
│                                                      [Save]    │
└────────────────────────────────────────────────────────────────┘
```

## 5. Resume Analyzer

```text
┌────────────────────────────────────────────────────────────────┐
│ Resume analyzer                         [Resume history ▼]     │
│ ┌─────────────────────────┐  ┌───────────────────────────────┐ │
│ │ Drop PDF / DOCX         │  │ Extracted draft / warnings    │ │
│ │ 5 MiB max               │  │ [Skills] [Education] [Work]    │ │
│ │ [Browse files]          │  │ □ React     [Confirm / retain]│ │
│ │ [Upload] [Extract]      │  │ □ Education [Edit details]    │ │
│ │ Status / retry          │  │ Missing sections / suggestions │ │
│ └─────────────────────────┘  └───────────────────────────────┘ │
│ [Delete resume]                        [Apply selected fields] │
└────────────────────────────────────────────────────────────────┘
```

## 6. Job Matching

```text
┌────────────────────────────────────────────────────────────────┐
│ Job matching                          [New description]        │
│ ┌──────────────────────────┐  ┌──────────────────────────────┐ │
│ │ Job title [__________]   │  │ Current match [score/100]    │ │
│ │ Description [________]   │  │ Required      [bar]          │ │
│ │ [Extract requirements]   │  │ Preferred     [bar]          │ │
│ │ Required / Preferred     │  │ Semantic      [bar / N/A]    │ │
│ │ [editable skill chips]   │  │ Experience    [bar / N/A]    │ │
│ │ [Confirm] [Match]        │  │ Mode / limitations [Gaps]    │ │
│ └──────────────────────────┘  └──────────────────────────────┘ │
│ Saved jobs [select]   [Rank selected]   [Comparable results]   │
└────────────────────────────────────────────────────────────────┘
```

## 7. Skill-Gap Analysis

```text
┌────────────────────────────────────────────────────────────────┐
│ Skill gaps    Target job [▼]   [Recalculate] [Generate roadmap] │
│ Matched [count]       Partial [count]       Missing [count]     │
│ [All] [Required] [Preferred]   [Status ▼]                      │
│ Skill       Priority   Evidence         Action                  │
│ Django      Required   Missing          [Learn] [Assessment]    │
│ PostgreSQL  Required   Retained draft   [Review]                 │
│ Git         Preferred  Confirmed claim  [Assessment]             │
│ Gap explanation / priority                 [Try in simulator]  │
└────────────────────────────────────────────────────────────────┘
```

## 8. Skill Assessments

```text
┌────────────────────────────────────────────────────────────────┐
│ Skill assessments                   [History] [Skill filter ▼] │
│ Supported tests  [Skill card: topics, question count, Start]    │
│ ┌──────────────────────────────────────┐ ┌─────────────────────┐│
│ │ Assessment / Question 2 of 5          │ │ Attempt navigation  ││
│ │ Question prompt                       │ │ 1  2  3  4  5       ││
│ │ ( ) Option A                         │ │ Answered / pending  ││
│ │ ( ) Option B                         │ │ No answer key       ││
│ │ ( ) Option C                         │ │ [Submit]            ││
│ │ [Previous]                    [Next] │ └─────────────────────┘│
│ └──────────────────────────────────────┘                        │
│ Result view: score, covered topics, evidence, improvement action │
└────────────────────────────────────────────────────────────────┘
```

## 9. Learning Roadmap

```text
┌────────────────────────────────────────────────────────────────┐
│ Learning roadmap   Target [▼]  Hours / week [__] [Replan]       │
│ Progress [completed / total]                Status / freshness  │
│ Week 1                            Week 2                        │
│ Day 1 □ Django basics (min)       Day 1 □ Exercise               │
│ Day 2 □ Build an endpoint         Day 2 □ Mini project           │
│ Day 3 ✓ Review SQL                 Day 3 □ Review / practice     │
│ Completed history [expand]             [Take assessment]       │
└────────────────────────────────────────────────────────────────┘
```

## 10. Career Readiness Simulator

```text
┌────────────────────────────────────────────────────────────────┐
│ Career simulator       Roles [multi-select]  [Reset scenario]  │
│ Missing skills to acquire         Current     Hypothetical      │
│ □ Django                          [score]     [score]            │
│ □ Docker                          [factor comparison bars]     │
│ □ PostgreSQL                      Delta [points]                │
│ [Calculate scenario]              Mode / evidence assumptions   │
│ Role comparison table                           [View roadmap] │
└────────────────────────────────────────────────────────────────┘
```

## 11. Settings

```text
┌────────────────────────────────────────────────────────────────┐
│ Settings                                                       │
│ Account | Email / display name                  [My profile]   │
│ Appearance | ( ) System ( ) Light ( ) Dark                    │
│ Data | Uploaded resumes [Manage]                               │
│ AI advice processing (if available) [Opt in / off]              │
│ Security                                         [Sign out]    │
│ Delete account [Confirm password / delete]                     │
└────────────────────────────────────────────────────────────────┘
```

## 12. Application tracker (stretch)

```text
┌────────────────────────────────────────────────────────────────┐
│ Applications             [Status filter]  [Add application]   │
│ Saved       Applied        Interview scheduled      Offer      │
│ [Company]   [Company]      [Company / date]          [Company] │
│ [Role]      [Role]         [Role / follow-up]        [Role]    │
│ Status menu includes Shortlisted and Rejected. Edit / delete.  │
└────────────────────────────────────────────────────────────────┘
```

## Mobile app shell (375px target)

```text
┌─────────────────────────┐
│ [Menu] CareerCompass [●]│
│ Dashboard               │
│ Target role [Select ▼]  │
│ ┌─────────────────────┐ │
│ │ Compatibility      │ │
│ │ [score / 100]       │ │
│ │ Mode / explanation  │ │
│ └─────────────────────┘ │
│ ┌─────────────────────┐ │
│ │ Priority gaps       │ │
│ │ [See gaps]          │ │
│ └─────────────────────┘ │
│ ┌─────────────────────┐ │
│ │ Roadmap progress    │ │
│ │ [Continue]          │ │
│ └─────────────────────┘ │
│ Next sections stacked   │
└─────────────────────────┘
```
