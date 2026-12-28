# Lets the pipeline deploy without any AWS key stored on GitHub. GitHub proves
# which repository and branch a job belongs to, and AWS answers with a pass that
# lasts one hour. Created only if you set github_repository.

locals {
  github = var.github_repository == "" ? 0 : 1
}

resource "aws_iam_openid_connect_provider" "github" {
  count          = local.github
  url            = "https://token.actions.githubusercontent.com"
  client_id_list = ["sts.amazonaws.com"]
}

data "aws_iam_policy_document" "github_trust" {
  count = local.github

  statement {
    actions = ["sts:AssumeRoleWithWebIdentity"]

    principals {
      type        = "Federated"
      identifiers = [aws_iam_openid_connect_provider.github[0].arn]
    }

    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:aud"
      values   = ["sts.amazonaws.com"]
    }

    # Only the main branch of our own repository.
    condition {
      test     = "StringEquals"
      variable = "token.actions.githubusercontent.com:sub"
      values   = ["repo:${var.github_repository}:ref:refs/heads/main"]
    }
  }
}

# Everything the pipeline may do: find the app server, open and close SSH on
# it, and log in to it.
data "aws_iam_policy_document" "github_deploy" {
  count = local.github

  statement {
    actions   = ["ec2:DescribeInstances"] # AWS cannot limit this one further
    resources = ["*"]
  }

  statement {
    actions   = ["ec2:AuthorizeSecurityGroupIngress", "ec2:RevokeSecurityGroupIngress"]
    resources = [aws_security_group.app.arn]
  }

  statement {
    actions   = ["ec2-instance-connect:SendSSHPublicKey"]
    resources = [aws_instance.server["app"].arn]

    condition {
      test     = "StringEquals"
      variable = "ec2:osuser"
      values   = ["ubuntu"]
    }
  }
}

resource "aws_iam_role" "github_deploy" {
  count              = local.github
  name               = "${var.project}-github-deploy"
  assume_role_policy = data.aws_iam_policy_document.github_trust[0].json
}

resource "aws_iam_role_policy" "github_deploy" {
  count  = local.github
  name   = "deploy"
  role   = aws_iam_role.github_deploy[0].id
  policy = data.aws_iam_policy_document.github_deploy[0].json
}
