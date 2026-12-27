package demo;

public class Circle extends Base {
    private double radius;

    public Circle(double radius) {
        super("circle");
        this.radius = radius;
    }

    @Override
    public double area() {
        return 3.14 * radius * radius;
    }

    public Circle scale(double factor, Circle other) {
        return this;
    }
}
