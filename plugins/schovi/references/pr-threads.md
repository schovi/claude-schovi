# PR review threads

How to read the open review threads of a GitHub PR and reply to them.

## List the threads

Only GraphQL returns the resolution state.

```bash
gh api graphql -f query='
query($owner:String!,$repo:String!,$number:Int!){
  repository(owner:$owner,name:$repo){
    pullRequest(number:$number){
      reviewThreads(first:100){
        nodes{
          id
          isResolved
          isOutdated
          comments(first:1){ nodes{ databaseId path line body author{login} } }
        }
      }
    }
  }
}' -F owner=<owner> -F repo=<repo> -F number=<number>
```

- Keep the threads where `isResolved` is false
- `isOutdated` means the code moved after the comment. The ask may be handled already, or stale
- `id` is the thread, needed to resolve it. The first comment's `databaseId` is what you reply to

## Reply to a thread

```bash
gh api repos/<owner>/<repo>/pulls/<number>/comments/<databaseId>/replies \
  -f body="Switched to a single batched query in abc1234."
```
