package ev;

public interface Event {
    abstract class Builder {
        abstract Event build();

        Builder tag(String t) {
            return this;
        }
    }
}
