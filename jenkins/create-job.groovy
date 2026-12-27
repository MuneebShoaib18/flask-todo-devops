// Jenkins runs this each time it starts. The first time, it creates the
// pipeline job from the Jenkinsfile in our repository and starts a build.
import hudson.plugins.git.BranchSpec
import hudson.plugins.git.GitSCM
import jenkins.model.Jenkins
import org.jenkinsci.plugins.workflow.cps.CpsScmFlowDefinition
import org.jenkinsci.plugins.workflow.job.WorkflowJob

def jenkins = Jenkins.get()
if (jenkins.getItem('flask-todo-devops') == null) {
    def settings = System.getenv()
    def repository = GitSCM.createRepoList(settings.JENKINS_REPOSITORY, null)
    def branches = [new BranchSpec('*/' + settings.JENKINS_BRANCH)]
    def job = jenkins.createProject(WorkflowJob, 'flask-todo-devops')
    job.definition = new CpsScmFlowDefinition(
        new GitSCM(repository, branches, null, null, []), 'Jenkinsfile')
    job.save()
    job.scheduleBuild2(0)
}
