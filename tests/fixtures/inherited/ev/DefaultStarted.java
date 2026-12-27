package ev;

public class DefaultStarted implements Started {
    private StartedBuilder builder;

    public DefaultStarted(StartedBuilder builder) {
        this.builder = builder;
    }
}
