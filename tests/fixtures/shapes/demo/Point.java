package demo;

public record Point(int x, int y) {
    public Point {
    }

    public double dist(Point other) {
        return 0;
    }
}
